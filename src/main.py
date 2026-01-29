import logging
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from src.adapters.greenhouse import GreenhouseAdapter
from src.config import load_companies, settings
from src.core.differ import DiffEngine
from src.models.database import get_session, init_db
from src.models.job import JobLevel, RoleType
from src.notifiers.discord import DiscordNotifier
from src.utils.http_client import HttpClient

app = typer.Typer(name="radar", help="North America Intern/New Grad Job Signal Radar")
console = Console()

logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

ADAPTERS = {
    "greenhouse": GreenhouseAdapter,
}


def get_adapter(ats_type: str, http_client: HttpClient):
    adapter_class = ADAPTERS.get(ats_type)
    if not adapter_class:
        raise ValueError(f"Unknown ATS type: {ats_type}")
    return adapter_class(http_client)


@app.command()
def scan(
    notify: Annotated[bool, typer.Option(help="Send Discord notifications")] = True,
    company_filter: Annotated[str | None, typer.Option("--company", "-c", help="Filter by company name")] = None,
    level_filter: Annotated[str | None, typer.Option("--level", "-l", help="Filter by level (intern/new_grad)")] = None,
):
    """Scan all configured companies for new job postings."""
    init_db()
    companies = load_companies()

    if not companies:
        console.print("[yellow]No companies configured. Add companies to config/companies.yaml[/yellow]")
        return

    if company_filter:
        companies = [c for c in companies if company_filter.lower() in c["name"].lower()]

    notifier = None
    if notify and settings.discord_webhook_url:
        notifier = DiscordNotifier(settings.discord_webhook_url)

    total_new = 0
    total_closed = 0
    total_reopened = 0

    with HttpClient() as http:
        for company_config in companies:
            name = company_config["name"]
            slug = company_config["slug"]
            ats_type = company_config["ats"]

            if ats_type not in ADAPTERS:
                logger.warning(f"Skipping {name}: unsupported ATS type '{ats_type}'")
                continue

            try:
                adapter = get_adapter(ats_type, http)
                raw_jobs = adapter.fetch_jobs(slug)
                normalized = [adapter.normalize(job, name) for job in raw_jobs]

                with get_session() as session:
                    differ = DiffEngine(session)
                    result = differ.diff(name, normalized)

                    if level_filter:
                        target_level = JobLevel(level_filter)
                        result.new_jobs = [j for j in result.new_jobs if j.level == target_level]
                        result.reopened_jobs = [j for j in result.reopened_jobs if j.level == target_level]

                    if result.has_changes:
                        console.print(f"\n[bold]{name}[/bold]")
                        if result.new_jobs:
                            console.print(f"  [green]+{len(result.new_jobs)} new[/green]")
                            for job in result.new_jobs:
                                _print_job(job, "new")
                        if result.closed_jobs:
                            console.print(f"  [red]-{len(result.closed_jobs)} closed[/red]")
                        if result.reopened_jobs:
                            console.print(f"  [yellow]~{len(result.reopened_jobs)} reopened[/yellow]")
                            for job in result.reopened_jobs:
                                _print_job(job, "reopened")

                        if notifier:
                            notifier.notify_jobs(result.new_jobs, result.reopened_jobs)

                        total_new += len(result.new_jobs)
                        total_closed += len(result.closed_jobs)
                        total_reopened += len(result.reopened_jobs)

            except Exception as e:
                logger.error(f"Error scanning {name}: {e}")
                continue

    console.print(f"\n[bold]Summary:[/bold] +{total_new} new, -{total_closed} closed, ~{total_reopened} reopened")

    if notifier:
        notifier.close()


def _print_job(job, status: str):
    level_tag = f"[{job.level.value}]" if job.level != JobLevel.OTHER else ""
    role_tag = f"[{job.role_type.value}]" if job.role_type != RoleType.OTHER else ""
    location = f" @ {job.location}" if job.location else ""
    console.print(f"    {level_tag}{role_tag} {job.title}{location}")


@app.command()
def list_companies():
    """List all configured companies."""
    companies = load_companies()

    table = Table(title="Configured Companies")
    table.add_column("Name", style="cyan")
    table.add_column("Slug", style="green")
    table.add_column("ATS", style="yellow")

    for company in companies:
        table.add_row(company["name"], company["slug"], company["ats"])

    console.print(table)


@app.command()
def browse(
    company_filter: Annotated[str | None, typer.Option("--company", "-c", help="Filter by company name")] = None,
    level_filter: Annotated[str | None, typer.Option("--level", "-l", help="Filter by level (intern/new_grad/other)")] = None,
    role_filter: Annotated[str | None, typer.Option("--role", "-r", help="Filter by role (swe/mle/data/other)")] = None,
    status_filter: Annotated[str | None, typer.Option("--status", "-s", help="Filter by status (active/closed)")] = None,
    na_only: Annotated[bool, typer.Option("--na", help="Only show North America jobs")] = False,
    tech_only: Annotated[bool, typer.Option("--tech", help="Only show tech roles (SWE/MLE/DATA)")] = False,
    limit: Annotated[int, typer.Option("--limit", "-n", help="Limit number of results")] = 50,
):
    """Browse jobs in the database with filtering."""
    from sqlalchemy import select

    from src.models.job import Job, JobStatus

    init_db()

    with get_session() as session:
        query = select(Job).order_by(Job.first_seen_at.desc())

        if company_filter:
            query = query.where(Job.company.ilike(f"%{company_filter}%"))
        if level_filter:
            query = query.where(Job.level == JobLevel(level_filter))
        if role_filter:
            query = query.where(Job.role_type == RoleType(role_filter))
        if status_filter:
            query = query.where(Job.status == JobStatus(status_filter))
        if na_only:
            query = query.where(Job.is_north_america == True)  # noqa: E712
        if tech_only:
            query = query.where(Job.role_type != RoleType.OTHER)

        query = query.limit(limit)
        jobs = session.execute(query).scalars().all()

        if not jobs:
            console.print("[yellow]No jobs found matching criteria[/yellow]")
            return

        table = Table(title=f"Jobs ({len(jobs)} results)")
        table.add_column("Company", style="cyan", no_wrap=True)
        table.add_column("Title", style="white")
        table.add_column("Location", style="dim")
        table.add_column("Level", style="green")
        table.add_column("Role", style="yellow")
        table.add_column("NA", style="blue")

        for job in jobs:
            level_str = job.level.value if job.level != JobLevel.OTHER else "-"
            role_str = job.role_type.value.upper() if job.role_type != RoleType.OTHER else "-"
            na_str = "✓" if job.is_north_america else "✗"

            table.add_row(
                job.company,
                job.title[:50] + "..." if len(job.title) > 50 else job.title,
                (job.location or "-")[:30],
                level_str,
                role_str,
                na_str,
            )

        console.print(table)


@app.command()
def target(
    limit: Annotated[int, typer.Option("--limit", "-n", help="Limit number of results")] = 100,
):
    """Show target jobs: Intern/New Grad + SWE/MLE/DATA + North America."""
    from sqlalchemy import select

    from src.models.job import Job, JobStatus

    init_db()

    with get_session() as session:
        query = (
            select(Job)
            .where(
                Job.status == JobStatus.ACTIVE,
                Job.level != JobLevel.OTHER,  # Intern or New Grad
                Job.role_type != RoleType.OTHER,  # SWE/MLE/DATA
                Job.is_north_america == True,  # noqa: E712
            )
            .order_by(Job.first_seen_at.desc())
            .limit(limit)
        )
        jobs = session.execute(query).scalars().all()

        if not jobs:
            console.print("[yellow]No target jobs found[/yellow]")
            return

        table = Table(title=f"Target Jobs ({len(jobs)} results) - Intern/NewGrad + Tech + NA")
        table.add_column("Company", style="cyan", no_wrap=True)
        table.add_column("Title", style="white")
        table.add_column("Location", style="dim")
        table.add_column("Level", style="green")
        table.add_column("Role", style="yellow")

        for job in jobs:
            table.add_row(
                job.company,
                job.title[:50] + "..." if len(job.title) > 50 else job.title,
                (job.location or "-")[:30],
                job.level.value,
                job.role_type.value.upper(),
            )

        console.print(table)


@app.command()
def review(
    mode: Annotated[str, typer.Argument(help="Review mode: 'missed-level' or 'missed-role'")] = "missed-level",
    limit: Annotated[int, typer.Option("--limit", "-n", help="Limit number of results")] = 50,
):
    """Review potentially missed jobs for manual inspection.

    Modes:
    - missed-level: Tech roles (SWE/MLE/DATA) but level=OTHER - might be intern/new_grad
    - missed-role: Intern/NewGrad but role=OTHER - might be tech roles
    """
    from sqlalchemy import select

    from src.models.job import Job, JobStatus

    init_db()

    with get_session() as session:
        if mode == "missed-level":
            # Tech roles but level is OTHER - might be missing intern/new_grad classification
            query = (
                select(Job)
                .where(
                    Job.status == JobStatus.ACTIVE,
                    Job.role_type != RoleType.OTHER,
                    Job.level == JobLevel.OTHER,
                    Job.is_north_america == True,  # noqa: E712
                )
                .order_by(Job.first_seen_at.desc())
                .limit(limit)
            )
            title = "Review: Tech roles with unknown level (might be Intern/NewGrad)"
        elif mode == "missed-role":
            # Intern/NewGrad but role is OTHER - might be missing tech role classification
            query = (
                select(Job)
                .where(
                    Job.status == JobStatus.ACTIVE,
                    Job.level != JobLevel.OTHER,
                    Job.role_type == RoleType.OTHER,
                    Job.is_north_america == True,  # noqa: E712
                )
                .order_by(Job.first_seen_at.desc())
                .limit(limit)
            )
            title = "Review: Intern/NewGrad with unknown role (might be SWE/MLE/DATA)"
        else:
            console.print(f"[red]Unknown mode: {mode}. Use 'missed-level' or 'missed-role'[/red]")
            return

        jobs = session.execute(query).scalars().all()

        if not jobs:
            console.print(f"[green]No jobs to review in mode '{mode}'[/green]")
            return

        table = Table(title=f"{title} ({len(jobs)} results)")
        table.add_column("Company", style="cyan", no_wrap=True)
        table.add_column("Title", style="white")
        table.add_column("Location", style="dim")
        table.add_column("Level", style="green")
        table.add_column("Role", style="yellow")

        for job in jobs:
            level_str = job.level.value if job.level != JobLevel.OTHER else "[red]-[/red]"
            role_str = job.role_type.value.upper() if job.role_type != RoleType.OTHER else "[red]-[/red]"

            table.add_row(
                job.company,
                job.title[:60] + "..." if len(job.title) > 60 else job.title,
                (job.location or "-")[:30],
                level_str,
                role_str,
            )

        console.print(table)


@app.command()
def stats():
    """Show database statistics."""
    init_db()

    from sqlalchemy import func, select

    from src.models.job import Job, JobStatus

    with get_session() as session:
        total = session.scalar(select(func.count(Job.id)))
        active = session.scalar(select(func.count(Job.id)).where(Job.status == JobStatus.ACTIVE))
        closed = session.scalar(select(func.count(Job.id)).where(Job.status == JobStatus.CLOSED))

        by_level = session.execute(
            select(Job.level, func.count(Job.id)).group_by(Job.level)
        ).all()

        by_company = session.execute(
            select(Job.company, func.count(Job.id))
            .where(Job.status == JobStatus.ACTIVE)
            .group_by(Job.company)
            .order_by(func.count(Job.id).desc())
            .limit(10)
        ).all()

    console.print(f"\n[bold]Database Statistics[/bold]")
    console.print(f"  Total jobs tracked: {total}")
    console.print(f"  Active: {active}, Closed: {closed}")

    console.print(f"\n[bold]By Level:[/bold]")
    for level, count in by_level:
        console.print(f"  {level.value}: {count}")

    if by_company:
        console.print(f"\n[bold]Top Companies (Active Jobs):[/bold]")
        for company, count in by_company:
            console.print(f"  {company}: {count}")


if __name__ == "__main__":
    app()
