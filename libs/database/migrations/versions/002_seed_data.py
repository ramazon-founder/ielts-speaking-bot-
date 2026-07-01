"""Seed data migration — populates IELTS questions, categories, feature flags,
system config, and subscription plans.

Revision ID: 002_seed_data
Revises: 001_initial_schema
Create Date: 2025-01-01 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid

# revision identifiers
revision = "002_seed_data"
down_revision = "001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Question Categories ───────────────────────────────────────────────
    categories_table = sa.table(
        "question_categories",
        sa.Column("category_id", UUID(as_uuid=True), primary_key=True),
        sa.Column("category_name", sa.String(100), unique=True),
        sa.Column("description", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.Column("version", sa.Integer),
    )

    now = sa.func.now()
    categories = {
        "work": "Work, careers, and professional life",
        "education": "Study habits, school experiences, and learning",
        "hometown": "Hometown, accommodation, and local area",
        "family": "Family members, relationships, and home life",
        "health": "Health, fitness, and lifestyle habits",
        "technology": "Technology, gadgets, and digital life",
        "food": "Food, cooking, dining, and cuisine",
        "travel": "Travel, holidays, and exploration",
        "environment": "Nature, weather, and environmental issues",
        "culture": "Traditions, customs, and cultural experiences",
        "shopping": "Shopping habits, consumer behaviour",
        "entertainment": "Movies, music, books, and hobbies",
        "sports": "Sports, exercise, and physical activities",
        "social_media": "Social networks, online communities, and digital communication",
        "memories": "Past experiences, memories, and life events",
        "future_plans": "Goals, aspirations, and future plans",
        "language": "Language learning and communication",
        "city_life": "City living, urban areas, and infrastructure",
        "neighbours": "Neighbourhoods and neighbours",
        "transport": "Transportation and commuting",
    }
    category_ids = {name: uuid.uuid4() for name in categories}

    rows = []
    for name, desc in categories.items():
        rows.append({
            "category_id": category_ids[name],
            "category_name": name,
            "description": desc,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        })
    op.bulk_insert(categories_table, rows)

    # ── Questions ─────────────────────────────────────────────────────────
    questions_table = sa.table(
        "questions",
        sa.Column("question_id", UUID(as_uuid=True)),
        sa.Column("category_id", UUID(as_uuid=True)),
        sa.Column("question_text", sa.Text),
        sa.Column("part", sa.Integer),
        sa.Column("difficulty", sa.String(20)),
        sa.Column("is_active", sa.Boolean),
        sa.Column("cue_card_points", JSONB),
        sa.Column("follow_up_topics", JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.Column("version", sa.Integer),
    )

    questions = [
        # ── Part 1: Work & Education ──────────────────────────────────────
        ("Do you work or study?", "work", 1, "beginner"),
        ("What do you do for a living?", "work", 1, "beginner"),
        ("Why did you choose your job?", "work", 1, "intermediate"),
        ("Do you enjoy your work? Why or why not?", "work", 1, "intermediate"),
        ("What are your career ambitions?", "work", 1, "intermediate"),
        ("Is there anything you dislike about your job?", "work", 1, "intermediate"),
        ("Would you like to change your job in the future?", "work", 1, "advanced"),
        ("What is the most interesting part of your work?", "work", 1, "intermediate"),
        ("Do you think it is important to enjoy your work?", "work", 1, "advanced"),
        ("What skills are most important for your job?", "work", 1, "advanced"),
        ("What do you study?", "education", 1, "beginner"),
        ("Why did you choose that subject?", "education", 1, "beginner"),
        ("Do you enjoy studying? Why or why not?", "education", 1, "intermediate"),
        ("What is the most interesting thing you have learned at university?", "education", 1, "intermediate"),
        ("Do you think online learning is as effective as classroom learning?", "education", 1, "advanced"),
        ("What changes would you like to see in your school or university?", "education", 1, "advanced"),

        # ── Part 1: Hometown & Living ─────────────────────────────────────
        ("Where is your hometown?", "hometown", 1, "beginner"),
        ("What do you like most about your hometown?", "hometown", 1, "beginner"),
        ("Is your hometown a good place for young people?", "hometown", 1, "intermediate"),
        ("How has your hometown changed over the years?", "hometown", 1, "intermediate"),
        ("What would you like to change about your hometown?", "hometown", 1, "advanced"),
        ("Do you live in a house or an apartment?", "hometown", 1, "beginner"),
        ("What is your favourite room in your home?", "hometown", 1, "intermediate"),
        ("Would you like to move to a different home in the future?", "hometown", 1, "intermediate"),

        # ── Part 1: Family ────────────────────────────────────────────────
        ("Do you have a big family?", "family", 1, "beginner"),
        ("How often do you see your family?", "family", 1, "beginner"),
        ("Who are you closest to in your family?", "family", 1, "intermediate"),
        ("What do you and your family do together?", "family", 1, "intermediate"),
        ("How has your family influenced you?", "family", 1, "advanced"),

        # ── Part 1: Health & Sports ───────────────────────────────────────
        ("Do you do any exercise regularly?", "health", 1, "beginner"),
        ("How do you stay fit and healthy?", "health", 1, "beginner"),
        ("Do you think health is important? Why?", "health", 1, "intermediate"),
        ("Do you play any sports?", "sports", 1, "beginner"),
        ("What sports do you enjoy watching?", "sports", 1, "beginner"),
        ("Do you think sport is important for children?", "sports", 1, "advanced"),

        # ── Part 1: Technology ────────────────────────────────────────────
        ("Do you use a computer a lot?", "technology", 1, "beginner"),
        ("How often do you use your phone?", "technology", 1, "beginner"),
        ("What apps do you use most often?", "technology", 1, "intermediate"),
        ("Do you think people spend too much time on their phones?", "technology", 1, "advanced"),
        ("How has technology changed your life?", "technology", 1, "intermediate"),
        ("Do you think AI will change the way we live?", "technology", 1, "advanced"),

        # ── Part 1: Food & Cooking ────────────────────────────────────────
        ("Do you enjoy cooking? Why or why not?", "food", 1, "beginner"),
        ("What is your favourite food?", "food", 1, "beginner"),
        ("Do you prefer eating at home or in restaurants?", "food", 1, "intermediate"),
        ("How often do you eat fast food?", "food", 1, "intermediate"),
        ("Do you think cooking is an important skill?", "food", 1, "advanced"),
        ("What traditional food is popular in your country?", "food", 1, "intermediate"),

        # ── Part 1: Travel ────────────────────────────────────────────────
        ("Do you like travelling?", "travel", 1, "beginner"),
        ("Where was the last place you visited?", "travel", 1, "beginner"),
        ("What type of holidays do you prefer?", "travel", 1, "intermediate"),
        ("Do you prefer travelling alone or with others?", "travel", 1, "intermediate"),
        ("How has travel changed in recent years?", "travel", 1, "advanced"),

        # ── Part 1: Social Media & Entertainment ──────────────────────────
        ("Do you use social media? Which platforms?", "social_media", 1, "beginner"),
        ("How much time do you spend on social media?", "social_media", 1, "beginner"),
        ("Do you think social media is a good thing?", "social_media", 1, "advanced"),
        ("What kind of entertainment do you enjoy?", "entertainment", 1, "beginner"),
        ("Do you prefer watching movies at home or in a cinema?", "entertainment", 1, "intermediate"),

        # ── Part 1: Shopping & Environment ────────────────────────────────
        ("Do you enjoy shopping?", "shopping", 1, "beginner"),
        ("Do you prefer shopping online or in physical stores?", "shopping", 1, "intermediate"),
        ("What do you usually buy when you go shopping?", "shopping", 1, "beginner"),
        ("Do you think climate change is a serious problem?", "environment", 1, "advanced"),
        ("How can people help to protect the environment?", "environment", 1, "intermediate"),
        ("Do you recycle things at home?", "environment", 1, "beginner"),

        # ── Part 1: Culture & Memories ────────────────────────────────────
        ("What is a popular tradition in your country?", "culture", 1, "intermediate"),
        ("Do you enjoy celebrating festivals?", "culture", 1, "beginner"),
        ("What is your happiest memory from childhood?", "memories", 1, "intermediate"),
        ("Do you think it is important to remember the past?", "memories", 1, "advanced"),

        # ── Part 1: Future Plans & Language ───────────────────────────────
        ("What are your plans for the future?", "future_plans", 1, "beginner"),
        ("Do you think it is important to set goals?", "future_plans", 1, "intermediate"),
        ("Why are you taking the IELTS exam?", "language", 1, "beginner"),
        ("How do you learn English outside of class?", "language", 1, "intermediate"),
        ("What difficulties do you face when learning English?", "language", 1, "advanced"),

        # ── Part 1: City Life, Transport, Neighbours ──────────────────────
        ("Do you live in a city or the countryside?", "city_life", 1, "beginner"),
        ("What do you like about your neighbourhood?", "neighbours", 1, "beginner"),
        ("How do you usually get to work or school?", "transport", 1, "beginner"),
        ("Do you think public transport in your city is good?", "transport", 1, "intermediate"),

        # ── Part 2: Cue Card Questions ────────────────────────────────────
        (
            "Describe a time when you helped someone. You should say: who you helped, how you helped them, why you helped them, and explain how you felt about it.",
            "culture", 2, "beginner",
        ),
        (
            "Describe a place you would like to visit. You should say: where it is, why you want to go there, what you would do there, and explain why it appeals to you.",
            "travel", 2, "beginner",
        ),
        (
            "Describe a skill you would like to learn. You should say: what the skill is, why you want to learn it, how you would learn it, and explain how it would help you in the future.",
            "education", 2, "intermediate",
        ),
        (
            "Describe a challenging experience you have had. You should say: what the challenge was, when and where it happened, how you dealt with it, and explain what you learned from it.",
            "memories", 2, "intermediate",
        ),
        (
            "Describe a book or film that influenced you. You should say: what it was, when you experienced it, what it was about, and explain how it influenced your thinking or behaviour.",
            "entertainment", 2, "intermediate",
        ),
        (
            "Describe a person who has had a significant impact on your life. You should say: who the person is, how you met them, what they have done, and explain why they are important to you.",
            "family", 2, "intermediate",
        ),
        (
            "Describe a goal you have set for yourself. You should say: what the goal is, when you set it, what steps you are taking to achieve it, and explain how important it is to you.",
            "future_plans", 2, "intermediate",
        ),
        (
            "Describe a time when you had to make a difficult decision. You should say: what the decision was, what options you had, how you made the choice, and explain the outcome.",
            "memories", 2, "advanced",
        ),
        (
            "Describe a project or task you worked on that required teamwork. You should say: what the project was, who was involved, what your role was, and explain what you learned about teamwork.",
            "work", 2, "advanced",
        ),
        (
            "Describe an innovation that has improved the way people communicate. You should say: what the innovation is, when it became popular, how it changed communication, and explain whether you think it is a positive change.",
            "technology", 2, "advanced",
        ),
        (
            "Describe a cultural event or festival you have attended. You should say: what it was, where and when it took place, what activities were involved, and explain why it was a memorable experience.",
            "culture", 2, "intermediate",
        ),
        (
            "Describe a situation where you had to be patient. You should say: what the situation was, why patience was required, what you did while waiting, and explain how you felt afterwards.",
            "memories", 2, "advanced",
        ),

        # ── Part 3: Work & Education Discussion ───────────────────────────
        ("How has the nature of work changed in recent decades?", "work", 3, "advanced"),
        ("Do you think remote work will become more common in the future?", "work", 3, "advanced"),
        ("What are the advantages and disadvantages of working from home?", "work", 3, "advanced"),
        ("Should university education be free for everyone? Why or why not?", "education", 3, "advanced"),
        ("How might education change in the next 20 years?", "education", 3, "advanced"),
        ("Do you think the current education system adequately prepares young people for the future?", "education", 3, "advanced"),
        ("Is it better to specialise early or to study a broad range of subjects?", "education", 3, "advanced"),

        # ── Part 3: Technology Discussion ─────────────────────────────────
        ("What are the potential dangers of increasing reliance on technology?", "technology", 3, "advanced"),
        ("Should there be more regulation of technology companies?", "technology", 3, "advanced"),
        ("How has the internet changed the way people learn new skills?", "technology", 3, "advanced"),
        ("Do you think technology has made people more or less social?", "social_media", 3, "advanced"),

        # ── Part 3: Health & Environment Discussion ───────────────────────
        ("Why do some people find it difficult to maintain a healthy lifestyle?", "health", 3, "advanced"),
        ("Should governments do more to encourage healthy eating?", "health", 3, "advanced"),
        ("What responsibility do individuals have towards protecting the environment?", "environment", 3, "advanced"),
        ("How can governments balance economic growth with environmental protection?", "environment", 3, "advanced"),
        ("Do you think young people today are more environmentally aware than previous generations?", "environment", 3, "advanced"),

        # ── Part 3: Culture & Society Discussion ──────────────────────────
        ("How important is it for people to preserve their cultural traditions?", "culture", 3, "advanced"),
        ("How do globalisation and migration affect local cultures?", "culture", 3, "advanced"),
        ("Should governments invest in preserving historical sites and traditions?", "culture", 3, "advanced"),
        ("What are the effects of social media on society?", "social_media", 3, "advanced"),

        # ── Part 3: Travel & Transport Discussion ─────────────────────────
        ("How has tourism changed local communities in your country?", "travel", 3, "advanced"),
        ("What are the environmental impacts of mass tourism?", "travel", 3, "advanced"),
        ("How can cities reduce traffic congestion?", "transport", 3, "advanced"),
        ("Should public transport be subsidised by the government?", "transport", 3, "advanced"),

        # ── Part 3: Food & Lifestyle Discussion ───────────────────────────
        ("Why has fast food become so popular worldwide?", "food", 3, "advanced"),
        ("Do you think cooking skills are being lost in modern society?", "food", 3, "advanced"),
        ("How does what we eat affect our health and well-being?", "food", 3, "advanced"),

        # ── Part 3: Shopping & Consumerism Discussion ─────────────────────
        ("How has online shopping changed consumer behaviour?", "shopping", 3, "advanced"),
        ("Do you think people buy too many things they don't need?", "shopping", 3, "advanced"),
        ("What are the ethical considerations of fast fashion?", "shopping", 3, "advanced"),

        # ── Part 3: Future & Society Discussion ───────────────────────────
        ("What are the biggest challenges that future generations will face?", "future_plans", 3, "advanced"),
        ("How can young people prepare for an uncertain job market?", "future_plans", 3, "advanced"),
        ("Do you think people will be more or less happy in the future?", "future_plans", 3, "advanced"),
        ("What role should governments play in ensuring a good quality of life for citizens?", "city_life", 3, "advanced"),
        ("How can cities become more liveable and sustainable?", "city_life", 3, "advanced"),
        ("What are the advantages and disadvantages of living in a large city versus a small town?", "city_life", 3, "advanced"),
    ]

    question_rows = []
    for q_text, cat_name, part, difficulty in questions:
        question_rows.append({
            "question_id": uuid.uuid4(),
            "category_id": category_ids[cat_name],
            "question_text": q_text,
            "part": part,
            "difficulty": difficulty,
            "is_active": True,
            "cue_card_points": None,
            "follow_up_topics": None,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        })
    op.bulk_insert(questions_table, question_rows)

    # ── Subscription Plans ────────────────────────────────────────────────
    plans_table = sa.table(
        "subscription_plans",
        sa.Column("plan_id", UUID(as_uuid=True)),
        sa.Column("plan_name", sa.String(100)),
        sa.Column("tier_order", sa.Integer),
        sa.Column("billing_cycle", sa.String(20)),
        sa.Column("price_cents", sa.Integer),
        sa.Column("currency", sa.String(10)),
        sa.Column("max_evaluations_per_day", sa.Integer),
        sa.Column("features", JSONB),
        sa.Column("is_active", sa.Boolean),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.Column("version", sa.Integer),
    )

    plans = [
        {
            "plan_id": uuid.uuid4(),
            "plan_name": "free",
            "tier_order": 0,
            "billing_cycle": "one_time",
            "price_cents": 0,
            "currency": "USD",
            "max_evaluations_per_day": 5,
            "features": {"quick_check": True, "full_mock": False, "focused_practice": False, "progress_tracking": True},
            "is_active": True,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "plan_id": uuid.uuid4(),
            "plan_name": "pro_monthly",
            "tier_order": 1,
            "billing_cycle": "monthly",
            "price_cents": 999,
            "currency": "USD",
            "max_evaluations_per_day": 50,
            "features": {"quick_check": True, "full_mock": True, "focused_practice": True, "progress_tracking": True, "detailed_reports": True},
            "is_active": True,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "plan_id": uuid.uuid4(),
            "plan_name": "pro_annual",
            "tier_order": 2,
            "billing_cycle": "annual",
            "price_cents": 7999,
            "currency": "USD",
            "max_evaluations_per_day": 100,
            "features": {"quick_check": True, "full_mock": True, "focused_practice": True, "progress_tracking": True, "detailed_reports": True, "priority_support": True},
            "is_active": True,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
    ]
    op.bulk_insert(plans_table, plans)

    # ── Feature Flags ─────────────────────────────────────────────────────
    flags_table = sa.table(
        "feature_flags",
        sa.Column("flag_id", UUID(as_uuid=True)),
        sa.Column("flag_name", sa.String(100)),
        sa.Column("description", sa.Text),
        sa.Column("enabled", sa.Boolean),
        sa.Column("rollout_percentage", sa.Integer),
        sa.Column("target_user_ids", JSONB),
        sa.Column("target_groups", JSONB),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.Column("version", sa.Integer),
    )

    flags = [
        {
            "flag_id": uuid.uuid4(),
            "flag_name": "enable_full_mock_evaluations",
            "description": "Enable full mock IELTS evaluation mode",
            "enabled": True,
            "rollout_percentage": 100,
            "target_user_ids": None,
            "target_groups": None,
            "expires_at": None,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "flag_id": uuid.uuid4(),
            "flag_name": "enable_focused_practice",
            "description": "Enable focused practice mode for specific dimensions",
            "enabled": True,
            "rollout_percentage": 100,
            "target_user_ids": None,
            "target_groups": None,
            "expires_at": None,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "flag_id": uuid.uuid4(),
            "flag_name": "enable_pronunciation_analysis",
            "description": "Enable pronunciation analysis in evaluations",
            "enabled": False,
            "rollout_percentage": 0,
            "target_user_ids": None,
            "target_groups": None,
            "expires_at": None,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "flag_id": uuid.uuid4(),
            "flag_name": "enable_exercise_recommendations",
            "description": "Enable personalized exercise recommendations after evaluation",
            "enabled": False,
            "rollout_percentage": 0,
            "target_user_ids": None,
            "target_groups": None,
            "expires_at": None,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "flag_id": uuid.uuid4(),
            "flag_name": "enable_dark_mode",
            "description": "Enable dark mode in admin dashboard",
            "enabled": True,
            "rollout_percentage": 100,
            "target_user_ids": None,
            "target_groups": None,
            "expires_at": None,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
    ]
    op.bulk_insert(flags_table, flags)

    # ── System Config ─────────────────────────────────────────────────────
    config_table = sa.table(
        "system_config",
        sa.Column("config_id", UUID(as_uuid=True)),
        sa.Column("config_key", sa.String(100)),
        sa.Column("config_value", JSONB),
        sa.Column("description", sa.Text),
        sa.Column("is_encrypted", sa.Boolean),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
        sa.Column("version", sa.Integer),
    )

    configs = [
        {
            "config_id": uuid.uuid4(),
            "config_key": "evaluation_timeout_seconds",
            "config_value": {"value": 30},
            "description": "Maximum time to wait for AI evaluation to complete",
            "is_encrypted": False,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "config_id": uuid.uuid4(),
            "config_key": "max_audio_duration_seconds",
            "config_value": {"value": 300},
            "description": "Maximum allowed audio message duration in seconds",
            "is_encrypted": False,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "config_id": uuid.uuid4(),
            "config_key": "default_evaluation_mode",
            "config_value": {"value": "quick"},
            "description": "Default evaluation mode for new users",
            "is_encrypted": False,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "config_id": uuid.uuid4(),
            "config_key": "rate_limit_free_evaluations_per_day",
            "config_value": {"value": 5},
            "description": "Daily evaluation limit for free tier users",
            "is_encrypted": False,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "config_id": uuid.uuid4(),
            "config_key": "rate_limit_premium_evaluations_per_day",
            "config_value": {"value": 50},
            "description": "Daily evaluation limit for premium tier users",
            "is_encrypted": False,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
        {
            "config_id": uuid.uuid4(),
            "config_key": "question_rotation_days",
            "config_value": {"value": 7},
            "description": "Number of days before a question can be reused for a user",
            "is_encrypted": False,
            "created_at": now,
            "updated_at": now,
            "version": 1,
        },
    ]
    op.bulk_insert(config_table, configs)


def downgrade() -> None:
    op.execute("DELETE FROM system_config WHERE config_key IN ('evaluation_timeout_seconds','max_audio_duration_seconds','default_evaluation_mode','rate_limit_free_evaluations_per_day','rate_limit_premium_evaluations_per_day','question_rotation_days')")
    op.execute("DELETE FROM feature_flags WHERE flag_name IN ('enable_full_mock_evaluations','enable_focused_practice','enable_pronunciation_analysis','enable_exercise_recommendations','enable_dark_mode')")
    op.execute("DELETE FROM subscription_plans WHERE plan_name IN ('free','pro_monthly','pro_annual')")
    op.execute("DELETE FROM questions")
    op.execute("DELETE FROM question_categories")
