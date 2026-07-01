"""IELTS Speaking Question Bank — MVP (No Database Required).

Self-contained question bank with real IELTS speaking questions organized by:
- Part (1, 2, 3)
- Topic category (Education, Work, Family, Travel, Technology, etc.)
- Difficulty (easy, medium, hard)

Part 1 and Part 2 questions are linked to Part 3 discussion questions via
follow_up_ids, enabling the natural IELTS flow:
  Part 1 answer → deeper Part 3 discussion on the same topic
  Part 2 cue card → deeper Part 3 discussion on the same topic

Per-user tracking prevents question repetition within a session.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Question:
    """A single IELTS speaking question."""

    question_id: str
    text: str
    part: int  # 1, 2, or 3
    topic: str
    difficulty: str  # easy, medium, hard
    cue_card_points: list[str] | None = None  # For Part 2
    follow_up: str | None = None  # Optional follow-up hint
    follow_up_ids: list[str] = field(default_factory=list)  # Part 3 IDs linked to this question


# ═══════════════════════════════════════════════════════════════════════════════
# PART 3 questions are defined first so we can reference their IDs
# ═══════════════════════════════════════════════════════════════════════════════

PART3_QUESTIONS: list[Question] = [
    # --- Education ---
    Question("p3-edu-01", "Do you think education has changed in recent years? How?", 3, "education", "hard"),
    Question("p3-edu-02", "Is the education system in your country effective? Why or why not?", 3, "education", "hard"),
    Question("p3-edu-03", "Should university education be free? What are the advantages and disadvantages?", 3, "education", "hard"),
    Question("p3-edu-04", "Do you think online learning is as effective as classroom learning?", 3, "education", "hard"),
    Question("p3-edu-05", "How do you think technology will change education in the future?", 3, "education", "hard"),

    # --- Work ---
    Question("p3-work-01", "Do you think job satisfaction is more important than salary?", 3, "work", "hard"),
    Question("p3-work-02", "How has the concept of work changed in the past few decades?", 3, "work", "hard"),
    Question("p3-work-03", "Do you think people will work from home more in the future?", 3, "work", "hard"),
    Question("p3-work-04", "What qualities make a good leader in the workplace?", 3, "work", "hard"),
    Question("p3-work-05", "Do you think it is important for young people to have work experience before university?", 3, "work", "hard"),

    # --- Technology ---
    Question("p3-tech-01", "Do you think technology brings people closer together or pushes them apart?", 3, "technology", "hard"),
    Question("p3-tech-02", "Should there be limits on how much time children spend on screens?", 3, "technology", "hard"),
    Question("p3-tech-03", "What are the potential risks of relying too heavily on technology?", 3, "technology", "hard"),
    Question("p3-tech-04", "Do you think artificial intelligence will replace many jobs in the future?", 3, "technology", "hard"),
    Question("p3-tech-05", "How do you think social media affects mental health?", 3, "technology", "hard"),

    # --- Environment ---
    Question("p3-env-01", "Do you think individuals have a responsibility to protect the environment?", 3, "environment", "hard"),
    Question("p3-env-02", "What can governments do to reduce pollution?", 3, "environment", "hard"),
    Question("p3-env-03", "Do you think people care enough about climate change?", 3, "environment", "hard"),
    Question("p3-env-04", "How can cities become more environmentally friendly?", 3, "environment", "hard"),

    # --- Health ---
    Question("p3-health-01", "Do you think people are more health-conscious than they used to be?", 3, "health", "hard"),
    Question("p3-health-02", "Should governments tax unhealthy food to improve public health?", 3, "health", "hard"),
    Question("p3-health-03", "How does stress affect people's lives, and what can be done about it?", 3, "health", "hard"),
    Question("p3-health-04", "Do you think mental health is as important as physical health?", 3, "health", "hard"),

    # --- Culture ---
    Question("p3-culture-01", "How important is it to preserve traditional cultures in a globalised world?", 3, "culture", "hard"),
    Question("p3-culture-02", "Do you think cultural exchange is beneficial? Why?", 3, "culture", "hard"),
    Question("p3-culture-03", "How has globalisation affected local cultures in your country?", 3, "culture", "hard"),
    Question("p3-culture-04", "Should young people learn about their cultural heritage?", 3, "culture", "hard"),

    # --- Family ---
    Question("p3-family-01", "How have family structures changed in recent years?", 3, "family", "hard"),
    Question("p3-family-02", "Do you think the role of parents has changed compared to the past?", 3, "family", "hard"),
    Question("p3-family-03", "Is it important for children to spend time with their grandparents? Why?", 3, "family", "hard"),

    # --- Travel ---
    Question("p3-travel-01", "How has tourism changed the way people see the world?", 3, "travel", "hard"),
    Question("p3-travel-02", "Do you think mass tourism is harmful to local communities?", 3, "travel", "hard"),
    Question("p3-travel-03", "Will virtual reality replace the need to travel in the future?", 3, "travel", "hard"),

    # --- Food ---
    Question("p3-food-01", "How has the way people eat changed over the past few decades?", 3, "food", "hard"),
    Question("p3-food-02", "Should governments regulate the fast food industry more strictly?", 3, "food", "hard"),
    Question("p3-food-03", "Is traditional cooking dying out? What can be done to preserve it?", 3, "food", "hard"),

    # --- Hobbies ---
    Question("p3-hobby-01", "Why do people need hobbies? Are they becoming less common?", 3, "hobbies", "hard"),
    Question("p3-hobby-02", "How have people's leisure activities changed with technology?", 3, "hobbies", "hard"),
    Question("p3-hobby-03", "Do you think society puts too much pressure on people to be productive all the time?", 3, "hobbies", "hard"),

    # --- Weather ---
    Question("p3-weather-01", "How does extreme weather affect people's daily lives and economies?", 3, "weather", "hard"),
    Question("p3-weather-02", "Should governments invest more in climate change prevention?", 3, "weather", "hard"),

    # --- Reading ---
    Question("p3-read-01", "Do you think reading is becoming less popular? Why?", 3, "reading", "hard"),
    Question("p3-read-02", "How has the internet changed the way people consume information?", 3, "reading", "hard"),
]

# Build a lookup index for Part 3 questions by topic
_P3_BY_TOPIC: dict[str, list[Question]] = {}
for _q in PART3_QUESTIONS:
    _P3_BY_TOPIC.setdefault(_q.topic, []).append(_q)


# ═══════════════════════════════════════════════════════════════════════════════
# Question Bank
# ═══════════════════════════════════════════════════════════════════════════════

QUESTIONS: list[Question] = [
    # ═══════════════════════════════════════════════════════════════════════════
    # PART 1 — Introduction & Interview (personal questions, ~4-5 min)
    # ═══════════════════════════════════════════════════════════════════════════

    # --- Education ---
    Question("p1-edu-01", "Do you work or are you a student?", 1, "education", "easy"),
    Question("p1-edu-02", "What do you study?", 1, "education", "easy"),
    Question("p1-edu-03", "Why did you choose that subject?", 1, "education", "medium"),
    Question("p1-edu-04", "Do you enjoy your studies? Why or why not?", 1, "education", "medium"),
    Question("p1-edu-05", "What is the most interesting thing you have learned at university?", 1, "education", "medium"),
    Question("p1-edu-06", "Is there anything you would change about your studies?", 1, "education", "hard"),
    Question("p1-edu-07", "Do you think university education is important? Why?", 1, "education", "hard"),
    Question("p1-edu-08", "How do you usually study for exams?", 1, "education", "medium"),

    # --- Work ---
    Question("p1-work-01", "What do you do for work?", 1, "work", "easy"),
    Question("p1-work-02", "Do you enjoy your job? Why?", 1, "work", "easy"),
    Question("p1-work-03", "What are your main responsibilities at work?", 1, "work", "medium"),
    Question("p1-work-04", "Would you like to change your job in the future?", 1, "work", "medium"),
    Question("p1-work-05", "What is the best part of your job?", 1, "work", "medium"),
    Question("p1-work-06", "Do you prefer working alone or with others? Why?", 1, "work", "hard"),
    Question("p1-work-07", "What skills do you need for your job?", 1, "work", "medium"),

    # --- Family ---
    Question("p1-family-01", "Do you have a big family?", 1, "family", "easy"),
    Question("p1-family-02", "How often do you see your family?", 1, "family", "easy"),
    Question("p1-family-03", "Are you close to your family members?", 1, "family", "medium"),
    Question("p1-family-04", "Who are you closest to in your family? Why?", 1, "family", "medium"),
    Question("p1-family-05", "How has your family changed over the years?", 1, "family", "hard"),
    Question("p1-family-06", "Do you think family is important? Why?", 1, "family", "medium"),
    Question("p1-family-07", "What do you usually do together with your family?", 1, "family", "easy"),

    # --- Travel ---
    Question("p1-travel-01", "Do you like travelling?", 1, "travel", "easy"),
    Question("p1-travel-02", "Where was the last place you travelled to?", 1, "travel", "easy"),
    Question("p1-travel-03", "Do you prefer travelling alone or with others?", 1, "travel", "medium"),
    Question("p1-travel-04", "What kind of places do you like to visit?", 1, "travel", "medium"),
    Question("p1-travel-05", "Is there a place you would like to visit in the future?", 1, "travel", "medium"),
    Question("p1-travel-06", "Do you prefer beaches or mountains? Why?", 1, "travel", "hard"),
    Question("p1-travel-07", "How do you usually plan your trips?", 1, "travel", "medium"),

    # --- Technology ---
    Question("p1-tech-01", "Do you use a smartphone often?", 1, "technology", "easy"),
    Question("p1-tech-02", "What apps do you use the most?", 1, "technology", "easy"),
    Question("p1-tech-03", "How has technology changed your daily life?", 1, "technology", "medium"),
    Question("p1-tech-04", "Do you think people spend too much time on their phones?", 1, "technology", "hard"),
    Question("p1-tech-05", "What technology could you not live without?", 1, "technology", "medium"),
    Question("p1-tech-06", "Do you think artificial intelligence will change the world?", 1, "technology", "hard"),
    Question("p1-tech-07", "How do you feel about social media?", 1, "technology", "medium"),

    # --- Food & Cooking ---
    Question("p1-food-01", "Do you enjoy cooking?", 1, "food", "easy"),
    Question("p1-food-02", "What is your favourite food?", 1, "food", "easy"),
    Question("p1-food-03", "Do you prefer eating at home or in restaurants?", 1, "food", "medium"),
    Question("p1-food-04", "How often do you eat out?", 1, "food", "easy"),
    Question("p1-food-05", "Do you think cooking is an important skill?", 1, "food", "hard"),
    Question("p1-food-06", "What is a popular dish in your country?", 1, "food", "medium"),

    # --- Health & Exercise ---
    Question("p1-health-01", "Do you exercise regularly?", 1, "health", "easy"),
    Question("p1-health-02", "What kind of exercise do you do?", 1, "health", "easy"),
    Question("p1-health-03", "Do you think it is important to stay fit?", 1, "health", "medium"),
    Question("p1-health-04", "How do you usually relax after work?", 1, "health", "medium"),
    Question("p1-health-05", "Do you prefer outdoor or indoor exercise?", 1, "health", "medium"),
    Question("p1-health-06", "Do you think people today are healthier than in the past?", 1, "health", "hard"),

    # --- Weather & Seasons ---
    Question("p1-weather-01", "What is the weather like in your city?", 1, "weather", "easy"),
    Question("p1-weather-02", "What is your favourite season? Why?", 1, "weather", "easy"),
    Question("p1-weather-03", "Does the weather affect your mood?", 1, "weather", "medium"),
    Question("p1-weather-04", "What do you usually do when the weather is nice?", 1, "weather", "medium"),
    Question("p1-weather-05", "Do you think the weather has changed compared to the past?", 1, "weather", "hard"),

    # --- Hobbies & Free Time ---
    Question("p1-hobby-01", "What do you do in your free time?", 1, "hobbies", "easy"),
    Question("p1-hobby-02", "Do you have any hobbies?", 1, "hobbies", "easy"),
    Question("p1-hobby-03", "How did you get interested in that hobby?", 1, "hobbies", "medium"),
    Question("p1-hobby-04", "Do you prefer spending time alone or with friends?", 1, "hobbies", "medium"),
    Question("p1-hobby-05", "Have you picked up any new hobbies recently?", 1, "hobbies", "medium"),
    Question("p1-hobby-06", "Do you think hobbies are important? Why?", 1, "hobbies", "hard"),

    # --- Reading & Media ---
    Question("p1-read-01", "Do you like reading?", 1, "reading", "easy"),
    Question("p1-read-02", "What kind of books do you read?", 1, "reading", "easy"),
    Question("p1-read-03", "Do you prefer reading books or watching films?", 1, "reading", "medium"),
    Question("p1-read-04", "How often do you read?", 1, "reading", "easy"),
    Question("p1-read-05", "Did you read more when you were younger?", 1, "reading", "hard"),

    # ═══════════════════════════════════════════════════════════════════════════
    # PART 2 — Long Turn / Cue Card (1-2 minute talk, 1 min prep)
    # ═══════════════════════════════════════════════════════════════════════════

    Question(
        "p2-place-01", "Describe a place you would like to visit.",
        2, "travel", "easy",
        cue_card_points=["Where it is", "Why you want to go there", "What you would do there", "Who you would go with"],
    ),
    Question(
        "p2-person-01", "Describe someone who has had a significant influence on your life.",
        2, "family", "easy",
        cue_card_points=["Who this person is", "How you met them", "What they did that influenced you", "Why they are important to you"],
    ),
    Question(
        "p2-event-01", "Describe a memorable experience from your childhood.",
        2, "hobbies", "medium",
        cue_card_points=["What happened", "Where and when it took place", "Who was involved", "Why it was memorable"],
    ),
    Question(
        "p2-object-01", "Describe an object that is important to you.",
        2, "hobbies", "easy",
        cue_card_points=["What the object is", "When you got it", "Why it is important to you", "What you use it for"],
    ),
    Question(
        "p2-place-02", "Describe your favourite place to relax.",
        2, "hobbies", "easy",
        cue_card_points=["Where this place is", "How often you go there", "What you do there", "Why it helps you relax"],
    ),
    Question(
        "p2-event-02", "Describe a celebration or festival that is important in your country.",
        2, "culture", "medium",
        cue_card_points=["What the celebration is", "When it takes place", "How people celebrate it", "Why it is important"],
    ),
    Question(
        "p2-person-02", "Describe a teacher who had a positive impact on you.",
        2, "education", "medium",
        cue_card_points=["Who the teacher was", "What subject they taught", "What made them special", "How they influenced you"],
    ),
    Question(
        "p2-skill-01", "Describe a skill you would like to learn.",
        2, "education", "medium",
        cue_card_points=["What the skill is", "Why you want to learn it", "How you would learn it", "How it would benefit your life"],
    ),
    Question(
        "p2-event-03", "Describe a time when you helped someone.",
        2, "family", "medium",
        cue_card_points=["Who you helped", "What they needed help with", "How you helped them", "How you felt afterwards"],
    ),
    Question(
        "p2-change-01", "Describe a positive change that has happened in your life.",
        2, "work", "hard",
        cue_card_points=["What the change was", "When it happened", "Why it was positive", "How it affected your life"],
    ),
    Question(
        "p2-place-03", "Describe a city or town you have visited that you enjoyed.",
        2, "travel", "medium",
        cue_card_points=["Where it is", "When you visited", "What you did there", "Why you enjoyed it"],
    ),
    Question(
        "p2-media-01", "Describe a film or TV show that you enjoyed watching.",
        2, "reading", "medium",
        cue_card_points=["What it was called", "What it was about", "When you watched it", "Why you enjoyed it"],
    ),
    Question(
        "p2-goal-01", "Describe a goal you have set for yourself.",
        2, "work", "hard",
        cue_card_points=["What the goal is", "When you set it", "What steps you are taking to achieve it", "Why it is important to you"],
    ),
    Question(
        "p2-habit-01", "Describe a habit you have that you would like to change.",
        2, "health", "medium",
        cue_card_points=["What the habit is", "How often you do it", "Why you want to change it", "What you have tried to do about it"],
    ),
    Question(
        "p2-experience-01", "Describe a time when you learned something new.",
        2, "education", "easy",
        cue_card_points=["What you learned", "How you learned it", "Who taught you", "How you felt about learning it"],
    ),
]

# Add Part 3 questions to the main list
QUESTIONS.extend(PART3_QUESTIONS)

# Link Part 1 and Part 2 questions → Part 3 follow-ups by topic
_LINK_MAP: dict[str, list[str]] = {
    "education": ["p3-edu-01", "p3-edu-02", "p3-edu-03", "p3-edu-04", "p3-edu-05"],
    "work": ["p3-work-01", "p3-work-02", "p3-work-03", "p3-work-04", "p3-work-05"],
    "family": ["p3-family-01", "p3-family-02", "p3-family-03"],
    "travel": ["p3-travel-01", "p3-travel-02", "p3-travel-03"],
    "technology": ["p3-tech-01", "p3-tech-02", "p3-tech-03", "p3-tech-04", "p3-tech-05"],
    "food": ["p3-food-01", "p3-food-02", "p3-food-03"],
    "health": ["p3-health-01", "p3-health-02", "p3-health-03", "p3-health-04"],
    "weather": ["p3-weather-01", "p3-weather-02"],
    "hobbies": ["p3-hobby-01", "p3-hobby-02", "p3-hobby-03"],
    "reading": ["p3-read-01", "p3-read-02"],
}


def _assign_follow_ups() -> None:
    """Assign Part 3 follow-up IDs to all Part 1 and Part 2 questions."""
    for q in QUESTIONS:
        if q.part not in (1, 2):
            continue
        pool = _LINK_MAP.get(q.topic, [])
        if pool:
            count = min(2, len(pool))
            selected = random.sample(pool, count)  # noqa: S311
            q.follow_up_ids = selected


_assign_follow_ups()


# ─── Question Bank Manager ────────────────────────────────────────────────────


class QuestionBank:
    """Manages question selection and per-user tracking."""

    def __init__(self) -> None:
        self._questions = QUESTIONS
        self._used: dict[int, set[str]] = {}
        self._follow_ups_used: dict[int, set[str]] = {}

    def _get_used(self, chat_id: int) -> set[str]:
        if chat_id not in self._used:
            self._used[chat_id] = set()
        return self._used[chat_id]

    def _get_follow_ups_used(self, chat_id: int) -> set[str]:
        if chat_id not in self._follow_ups_used:
            self._follow_ups_used[chat_id] = set()
        return self._follow_ups_used[chat_id]

    def get_random_question(
        self,
        chat_id: int,
        part: int | None = None,
        topic: str | None = None,
        difficulty: str | None = None,
    ) -> Question | None:
        """Get a random question, avoiding recently used ones."""
        used = self._get_used(chat_id)

        candidates = [
            q
            for q in self._questions
            if q.question_id not in used
            and (part is None or q.part == part)
            and (topic is None or q.topic.lower() == topic.lower())
            and (difficulty is None or q.difficulty == difficulty)
        ]

        if not candidates:
            used.clear()
            candidates = [
                q
                for q in self._questions
                if (part is None or q.part == part)
                and (topic is None or q.topic.lower() == topic.lower())
                and (difficulty is None or q.difficulty == difficulty)
            ]

        if not candidates:
            return None

        question = random.choice(candidates)  # noqa: S311
        used.add(question.question_id)
        return question

    def get_follow_up(self, chat_id: int, from_question_id: str) -> Question | None:
        """Get a Part 3 follow-up question linked to a Part 1 or Part 2 question.

        Returns a random unused Part 3 question from the same topic.
        Falls back to any unused Part 3 on that topic, then resets if exhausted.
        """
        from_q = self.get_question_by_id(from_question_id)
        if from_q is None or from_q.part not in (1, 2):
            return None

        if not from_q.follow_up_ids:
            return None

        follow_ups_used = self._get_follow_ups_used(chat_id)

        # Try linked Part 3 questions first (unused ones)
        linked = [
            self.get_question_by_id(fid)
            for fid in from_q.follow_up_ids
            if fid not in follow_ups_used
        ]
        linked = [q for q in linked if q is not None]

        if linked:
            chosen = random.choice(linked)  # noqa: S311
            follow_ups_used.add(chosen.question_id)
            return chosen

        # Fallback: any Part 3 question on the same topic
        topic_pool = [
            q for q in self._questions
            if q.part == 3 and q.topic == from_q.topic and q.question_id not in follow_ups_used
        ]

        if topic_pool:
            chosen = random.choice(topic_pool)  # noqa: S311
            follow_ups_used.add(chosen.question_id)
            return chosen

        # All Part 3 on this topic used — reset and pick any
        follow_ups_used.clear()
        topic_pool = [q for q in self._questions if q.part == 3 and q.topic == from_q.topic]
        if topic_pool:
            chosen = random.choice(topic_pool)  # noqa: S311
            follow_ups_used.add(chosen.question_id)
            return chosen

        return None

    def has_follow_ups(self, question_id: str) -> bool:
        """Check if a question (Part 1 or Part 2) has Part 3 follow-ups."""
        q = self.get_question_by_id(question_id)
        return q is not None and q.part in (1, 2) and len(q.follow_up_ids) > 0

    def get_question_by_id(self, question_id: str) -> Question | None:
        for q in self._questions:
            if q.question_id == question_id:
                return q
        return None

    def get_topics(self, part: int | None = None) -> list[str]:
        """Get unique topic names, optionally filtered by part."""
        topics = set()
        for q in self._questions:
            if part is None or q.part == part:
                topics.add(q.topic)
        return sorted(topics)

    def get_stats(self, chat_id: int) -> dict[str, Any]:
        """Get usage stats for a user."""
        used = self._get_used(chat_id)
        part_counts = {1: 0, 2: 0, 3: 0}
        for q in self._questions:
            part_counts[q.part] = part_counts.get(q.part, 0) + 1
        return {
            "total_questions": len(self._questions),
            "by_part": part_counts,
            "used_by_user": len(used),
            "remaining": len(self._questions) - len(used),
        }


# ─── Singleton ────────────────────────────────────────────────────────────────

_question_bank: QuestionBank | None = None


def get_question_bank() -> QuestionBank:
    global _question_bank
    if _question_bank is None:
        _question_bank = QuestionBank()
    return _question_bank
