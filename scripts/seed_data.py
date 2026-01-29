"""Script to populate database with test data."""

import asyncio
import random
from datetime import datetime, timedelta

import sys
sys.path.insert(0, ".")

from app.database import init_db, async_session_maker
from app.models.ticket import Ticket, TicketPriority, TicketStatus
from app.models.sla_rule import SLARule
from app.models.notification import NotificationConfig
from app.services.sla_calculator import SLACalculator


# Default SLA rules
DEFAULT_SLA_RULES = [
    {
        "priority": TicketPriority.CRITICAL,
        "response_time_hours": 1,
        "resolution_time_hours": 4,
        "description": "Критический приоритет: реакция 1 час, решение 4 часа"
    },
    {
        "priority": TicketPriority.HIGH,
        "response_time_hours": 4,
        "resolution_time_hours": 24,
        "description": "Высокий приоритет: реакция 4 часа, решение 24 часа"
    },
    {
        "priority": TicketPriority.MEDIUM,
        "response_time_hours": 8,
        "resolution_time_hours": 72,
        "description": "Средний приоритет: реакция 8 часов, решение 72 часа"
    },
    {
        "priority": TicketPriority.LOW,
        "response_time_hours": 24,
        "resolution_time_hours": 168,
        "description": "Низкий приоритет: реакция 24 часа, решение 7 дней"
    },
]

# Sample ticket data
TICKET_TITLES = [
    "Не работает авторизация в системе",
    "Ошибка при формировании отчёта",
    "Проблема с загрузкой файлов",
    "Медленная работа приложения",
    "Ошибка 500 при сохранении данных",
    "Не отображаются графики",
    "Проблема с интеграцией",
    "Ошибка синхронизации данных",
    "Не работает поиск",
    "Проблема с уведомлениями",
    "Ошибка экспорта в Excel",
    "Не загружается страница",
    "Проблема с правами доступа",
    "Ошибка валидации формы",
    "Не работает фильтрация",
]

CATEGORIES = ["Авторизация", "Отчёты", "Интеграция", "Производительность", "UI/UX", "Данные"]
ASSIGNEES = ["Иванов И.И.", "Петров П.П.", "Сидорова А.А.", "Козлов К.К.", "Новикова Н.Н."]


def generate_ticket_data(
    ticket_num: int,
    created_at: datetime,
    priority: TicketPriority,
    sla_rule: dict,
    should_violate_response: bool = False,
    should_violate_resolution: bool = False
) -> dict:
    """Generate a single ticket with optional SLA violations."""
    
    # Determine response time
    response_hours = sla_rule["response_time_hours"]
    if should_violate_response:
        # Violate by 20-100% of allowed time
        actual_response_hours = response_hours * (1.2 + random.random() * 0.8)
    else:
        # Within SLA (50-90% of allowed time)
        actual_response_hours = response_hours * (0.5 + random.random() * 0.4)
    
    first_response_at = created_at + timedelta(hours=actual_response_hours)
    
    # Determine resolution time (only if ticket is resolved)
    resolved_at = None
    status = random.choice([TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED, TicketStatus.CLOSED])
    
    if status in [TicketStatus.RESOLVED, TicketStatus.CLOSED]:
        resolution_hours = sla_rule["resolution_time_hours"]
        if should_violate_resolution:
            actual_resolution_hours = resolution_hours * (1.1 + random.random() * 0.5)
        else:
            actual_resolution_hours = resolution_hours * (0.3 + random.random() * 0.6)
        
        resolved_at = created_at + timedelta(hours=actual_resolution_hours)
    
    return {
        "external_id": f"TICKET-{ticket_num:05d}",
        "title": random.choice(TICKET_TITLES),
        "description": f"Тестовое описание тикета #{ticket_num}",
        "priority": priority,
        "status": status,
        "category": random.choice(CATEGORIES),
        "assignee": random.choice(ASSIGNEES),
        "created_at": created_at,
        "first_response_at": first_response_at,
        "resolved_at": resolved_at
    }


async def seed_sla_rules(session):
    """Create default SLA rules."""
    print("Creating SLA rules...")
    
    for rule_data in DEFAULT_SLA_RULES:
        rule = SLARule(**rule_data)
        session.add(rule)
    
    await session.commit()
    print(f"  Created {len(DEFAULT_SLA_RULES)} SLA rules")


async def seed_notification_config(session):
    """Create default notification configuration."""
    print("Creating notification config...")
    
    config = NotificationConfig(
        threshold_percent=10.0,
        email_recipients="admin@example.com",
        email_enabled=False,
        webhook_url="https://webhook.site/your-unique-url",
        webhook_enabled=True,
        is_active=True
    )
    session.add(config)
    await session.commit()
    print("  Created notification config (threshold: 10%)")


async def seed_tickets(session, num_tickets: int = 60, days_back: int = 7):
    """Create test tickets with various SLA statuses."""
    print(f"Creating {num_tickets} tickets over {days_back} days...")
    
    # Load SLA rules for reference
    sla_rules = {rule["priority"]: rule for rule in DEFAULT_SLA_RULES}
    
    tickets_per_day = num_tickets // days_back
    ticket_num = 1
    
    for day_offset in range(days_back, 0, -1):
        base_date = datetime.utcnow() - timedelta(days=day_offset)
        
        for _ in range(tickets_per_day):
            # Random creation time within the day
            created_at = base_date + timedelta(
                hours=random.randint(8, 18),
                minutes=random.randint(0, 59)
            )
            
            # Random priority with distribution
            priority = random.choices(
                [TicketPriority.CRITICAL, TicketPriority.HIGH, TicketPriority.MEDIUM, TicketPriority.LOW],
                weights=[10, 25, 40, 25]
            )[0]
            
            # 15% chance of response violation, 10% chance of resolution violation
            should_violate_response = random.random() < 0.15
            should_violate_resolution = random.random() < 0.10
            
            ticket_data = generate_ticket_data(
                ticket_num=ticket_num,
                created_at=created_at,
                priority=priority,
                sla_rule=sla_rules[priority],
                should_violate_response=should_violate_response,
                should_violate_resolution=should_violate_resolution
            )
            
            ticket = Ticket(**ticket_data)
            session.add(ticket)
            ticket_num += 1
    
    await session.commit()
    print(f"  Created {ticket_num - 1} tickets")


async def calculate_violations(session):
    """Calculate SLA violations for all tickets."""
    print("Calculating SLA violations...")
    
    calculator = SLACalculator(session)
    tickets_processed, violations = await calculator.process_all_pending_tickets()
    
    print(f"  Processed {tickets_processed} tickets")
    print(f"  Found {len(violations)} violations")


async def main():
    """Main seeding function."""
    print("=" * 50)
    print("SLA Analytics - Database Seeding")
    print("=" * 50)
    
    # Initialize database
    print("\nInitializing database...")
    await init_db()
    
    async with async_session_maker() as session:
        # Seed data
        await seed_sla_rules(session)
        await seed_notification_config(session)
        await seed_tickets(session, num_tickets=60, days_back=7)
        await calculate_violations(session)
    
    print("\n" + "=" * 50)
    print("Seeding complete!")
    print("=" * 50)
    print("\nYou can now run the application with:")
    print("  uvicorn app.main:app --reload")
    print("\nAPI documentation available at:")
    print("  http://localhost:8000/docs")


if __name__ == "__main__":
    asyncio.run(main())
