"""Scheduler for periodic SLA tasks."""

import logging
from datetime import date, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select

from app.config import settings
from app.database import async_session_maker
from app.models.notification import NotificationConfig
from app.services.sla_calculator import SLACalculator
from app.services.report_generator import ReportGenerator
from app.services.notifier import Notifier

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def daily_sla_report_job():
    """
    Daily job to:
    1. Calculate SLA violations for yesterday
    2. Generate daily report
    3. Send notifications if threshold exceeded
    """
    logger.info("Starting daily SLA report job...")
    
    yesterday = date.today() - timedelta(days=1)
    
    async with async_session_maker() as session:
        try:
            # Step 1: Calculate SLA violations
            calculator = SLACalculator(session)
            tickets_processed, violations = await calculator.process_tickets_for_date(yesterday)
            logger.info(
                f"Processed {tickets_processed} tickets, found {len(violations)} new violations"
            )
            
            # Step 2: Generate report
            generator = ReportGenerator(session)
            report = await generator.generate_daily_report(yesterday)
            logger.info(
                f"Generated report for {yesterday}: "
                f"{report.total_tickets} tickets, "
                f"{report.violation_rate:.1f}% violations"
            )
            
            # Step 3: Get notification config and send if needed
            config_result = await session.execute(
                select(NotificationConfig).where(NotificationConfig.is_active == True).limit(1)
            )
            config = config_result.scalar_one_or_none()
            
            if config:
                notifier = Notifier(config)
                results = await notifier.send_report_notification(report)
                
                for result in results:
                    if result.success:
                        logger.info(f"Notification sent via {result.channel}: {result.message}")
                    else:
                        logger.error(f"Notification failed via {result.channel}: {result.error}")
            else:
                logger.warning("No notification config found, skipping notifications")
            
            logger.info("Daily SLA report job completed successfully")
            
        except Exception as e:
            logger.error(f"Error in daily SLA report job: {e}", exc_info=True)


def start_scheduler():
    """Start the scheduler with configured jobs."""
    # Add daily report job
    scheduler.add_job(
        daily_sla_report_job,
        trigger=CronTrigger(
            hour=settings.daily_report_hour,
            minute=settings.daily_report_minute
        ),
        id="daily_sla_report",
        name="Daily SLA Report Generation",
        replace_existing=True
    )
    
    scheduler.start()
    logger.info(
        f"Scheduler started. Daily report scheduled at "
        f"{settings.daily_report_hour:02d}:{settings.daily_report_minute:02d}"
    )


def stop_scheduler():
    """Stop the scheduler gracefully."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")


async def run_daily_report_now():
    """Manually trigger the daily report job."""
    await daily_sla_report_job()
