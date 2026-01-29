"""Service for sending notifications via email and webhook."""

import logging
from typing import Optional
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import aiosmtplib
import httpx

from app.config import settings
from app.schemas.report import DailyReport
from app.models.notification import NotificationConfig

logger = logging.getLogger(__name__)


class NotificationResult:
    """Result of a notification attempt."""
    
    def __init__(
        self,
        success: bool,
        channel: str,
        message: str = "",
        error: Optional[str] = None
    ):
        self.success = success
        self.channel = channel
        self.message = message
        self.error = error
    
    def __repr__(self) -> str:
        status = "OK" if self.success else f"FAILED: {self.error}"
        return f"<NotificationResult({self.channel}: {status})>"


class Notifier:
    """Service for sending SLA violation notifications."""
    
    def __init__(self, config: Optional[NotificationConfig] = None):
        self.config = config
    
    async def send_report_notification(
        self,
        report: DailyReport,
        force: bool = False
    ) -> list[NotificationResult]:
        """
        Send notification about a daily report.
        
        Args:
            report: The daily report to send
            force: If True, send even if threshold not exceeded
        
        Returns:
            List of notification results for each channel
        """
        results = []
        
        # Check if notification should be sent
        if not force and not report.threshold_exceeded:
            logger.info(f"Skipping notification - threshold not exceeded ({report.violation_rate}%)")
            return results
        
        # Send via enabled channels
        if self.config:
            if self.config.email_enabled and self.config.email_recipients:
                result = await self.send_email(report)
                results.append(result)
            
            if self.config.webhook_enabled and self.config.webhook_url:
                result = await self.send_webhook(report, self.config.webhook_url)
                results.append(result)
        else:
            # Use default settings
            if settings.webhook_url:
                result = await self.send_webhook(report, settings.webhook_url)
                results.append(result)
        
        return results
    
    async def send_email(self, report: DailyReport) -> NotificationResult:
        """Send report notification via email."""
        if not self.config or not self.config.email_recipients:
            return NotificationResult(
                success=False,
                channel="email",
                error="No email recipients configured"
            )
        
        try:
            # Build email content
            subject = self._build_email_subject(report)
            body = self._build_email_body(report)
            
            message = MIMEMultipart("alternative")
            message["From"] = settings.smtp_from
            message["To"] = self.config.email_recipients
            message["Subject"] = subject
            
            # Add plain text body
            message.attach(MIMEText(body, "plain", "utf-8"))
            
            # Add HTML body
            html_body = self._build_email_html(report)
            message.attach(MIMEText(html_body, "html", "utf-8"))
            
            # Send email
            await aiosmtplib.send(
                message,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                username=settings.smtp_user if settings.smtp_user else None,
                password=settings.smtp_password if settings.smtp_password else None,
                use_tls=settings.smtp_use_tls
            )
            
            logger.info(f"Email sent to {self.config.email_recipients}")
            return NotificationResult(
                success=True,
                channel="email",
                message=f"Sent to {self.config.email_recipients}"
            )
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return NotificationResult(
                success=False,
                channel="email",
                error=str(e)
            )
    
    async def send_webhook(
        self,
        report: DailyReport,
        webhook_url: str
    ) -> NotificationResult:
        """Send report notification via webhook."""
        try:
            payload = {
                "event": "sla_daily_report",
                "timestamp": report.generated_at.isoformat(),
                "report": {
                    "date": report.report_date.isoformat(),
                    "total_tickets": report.total_tickets,
                    "total_violations": report.total_violations,
                    "response_violations": report.response_violations,
                    "resolution_violations": report.resolution_violations,
                    "violation_rate": report.violation_rate,
                    "threshold_percent": report.threshold_percent,
                    "threshold_exceeded": report.threshold_exceeded,
                    "summary": report.summary,
                    "by_priority": [
                        {
                            "priority": ps.priority.value,
                            "total_tickets": ps.total_tickets,
                            "total_violations": ps.total_violations,
                            "violation_rate": ps.violation_rate
                        }
                        for ps in report.by_priority
                    ]
                }
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    webhook_url,
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                response.raise_for_status()
            
            logger.info(f"Webhook sent to {webhook_url}")
            return NotificationResult(
                success=True,
                channel="webhook",
                message=f"POST {webhook_url} - Status {response.status_code}"
            )
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Webhook HTTP error: {e}")
            return NotificationResult(
                success=False,
                channel="webhook",
                error=f"HTTP {e.response.status_code}: {e.response.text[:200]}"
            )
        except Exception as e:
            logger.error(f"Webhook error: {e}")
            return NotificationResult(
                success=False,
                channel="webhook",
                error=str(e)
            )
    
    def _build_email_subject(self, report: DailyReport) -> str:
        """Build email subject line."""
        status = "⚠️ ALERT" if report.threshold_exceeded else "✓ OK"
        return f"[SLA Report] {status} - {report.report_date.strftime('%d.%m.%Y')} - {report.violation_rate:.1f}% нарушений"
    
    def _build_email_body(self, report: DailyReport) -> str:
        """Build plain text email body."""
        lines = [
            f"SLA Отчёт за {report.report_date.strftime('%d.%m.%Y')}",
            "=" * 50,
            "",
            f"Всего тикетов: {report.total_tickets}",
            f"Всего нарушений: {report.total_violations}",
            f"  - По времени реакции: {report.response_violations}",
            f"  - По времени решения: {report.resolution_violations}",
            f"Процент нарушений: {report.violation_rate:.1f}%",
            f"Порог уведомлений: {report.threshold_percent}%",
            "",
        ]
        
        if report.threshold_exceeded:
            lines.append("⚠️ ВНИМАНИЕ: Порог нарушений превышен!")
            lines.append("")
        
        lines.append("Разбивка по приоритетам:")
        lines.append("-" * 30)
        
        for ps in report.by_priority:
            if ps.total_tickets > 0:
                lines.append(
                    f"{ps.priority.value.upper()}: "
                    f"{ps.total_tickets} тикетов, "
                    f"{ps.total_violations} нарушений ({ps.violation_rate:.1f}%)"
                )
        
        lines.append("")
        lines.append(f"Отчёт сгенерирован: {report.generated_at.strftime('%d.%m.%Y %H:%M:%S')} UTC")
        
        return "\n".join(lines)
    
    def _build_email_html(self, report: DailyReport) -> str:
        """Build HTML email body."""
        status_color = "#dc3545" if report.threshold_exceeded else "#28a745"
        status_text = "ВНИМАНИЕ: Порог превышен!" if report.threshold_exceeded else "В пределах нормы"
        
        priority_rows = ""
        for ps in report.by_priority:
            if ps.total_tickets > 0:
                priority_rows += f"""
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;">{ps.priority.value.upper()}</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{ps.total_tickets}</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{ps.total_violations}</td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{ps.violation_rate:.1f}%</td>
                </tr>
                """
        
        return f"""
        <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2 style="color: #333;">SLA Отчёт за {report.report_date.strftime('%d.%m.%Y')}</h2>
            
            <div style="background-color: {status_color}; color: white; padding: 10px; border-radius: 5px; margin-bottom: 20px;">
                <strong>{status_text}</strong> — {report.violation_rate:.1f}% нарушений (порог: {report.threshold_percent}%)
            </div>
            
            <h3>Общая статистика</h3>
            <ul>
                <li>Всего тикетов: <strong>{report.total_tickets}</strong></li>
                <li>Всего нарушений: <strong>{report.total_violations}</strong></li>
                <li>По времени реакции: {report.response_violations}</li>
                <li>По времени решения: {report.resolution_violations}</li>
            </ul>
            
            <h3>По приоритетам</h3>
            <table style="border-collapse: collapse; width: 100%;">
                <thead>
                    <tr style="background-color: #f5f5f5;">
                        <th style="padding: 8px; border: 1px solid #ddd;">Приоритет</th>
                        <th style="padding: 8px; border: 1px solid #ddd;">Тикетов</th>
                        <th style="padding: 8px; border: 1px solid #ddd;">Нарушений</th>
                        <th style="padding: 8px; border: 1px solid #ddd;">%</th>
                    </tr>
                </thead>
                <tbody>
                    {priority_rows}
                </tbody>
            </table>
            
            <p style="color: #666; font-size: 12px; margin-top: 20px;">
                Отчёт сгенерирован: {report.generated_at.strftime('%d.%m.%Y %H:%M:%S')} UTC
            </p>
        </body>
        </html>
        """
    
    async def send_test_notification(
        self,
        webhook_url: Optional[str] = None,
        email_recipients: Optional[str] = None
    ) -> list[NotificationResult]:
        """Send a test notification to verify configuration."""
        from datetime import date
        
        # Create a test report
        test_report = DailyReport(
            report_date=date.today(),
            generated_at=datetime.utcnow(),
            total_tickets=10,
            total_violations=2,
            response_violations=1,
            resolution_violations=1,
            violation_rate=20.0,
            threshold_percent=10.0,
            threshold_exceeded=True,
            by_priority=[],
            summary="Тестовое уведомление для проверки настроек"
        )
        
        results = []
        
        if webhook_url:
            result = await self.send_webhook(test_report, webhook_url)
            results.append(result)
        
        if email_recipients and self.config:
            original_recipients = self.config.email_recipients
            self.config.email_recipients = email_recipients
            result = await self.send_email(test_report)
            self.config.email_recipients = original_recipients
            results.append(result)
        
        return results


# Import datetime for test notification
from datetime import datetime
