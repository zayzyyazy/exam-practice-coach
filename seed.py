from __future__ import annotations

from db import create_course, create_subtopic, create_topic, fetch_all_courses, init_db


SEED_DATA = {
    "Mathe": {
        "description": "Analysis, Lineare Algebra, Stochastik",
        "topics": {
            "Analysis": ["Grenzwerte", "Ableitungen", "Integrale", "Reihen"],
            "Lineare Algebra": ["Matrizen", "Lineare Gleichungssysteme", "Eigenwerte"],
            "Stochastik": ["Wahrscheinlichkeit", "Verteilungen", "Hypothesentests"],
        },
    },
    "Python": {
        "description": "Programming foundations to exam-level practice",
        "topics": {
            "Basics": ["Datentypen", "Kontrollfluss", "Funktionen"],
            "Data Structures": ["Listen", "Dictionaries", "Sets", "Tuples"],
            "OOP": ["Klassen", "Vererbung", "Dunder-Methoden"],
            "Algorithms": ["Komplexitaet", "Sortieren", "Rekursion"],
        },
    },
}


def seed_if_empty() -> None:
    init_db()
    if fetch_all_courses():
        return
    for course_name, config in SEED_DATA.items():
        course = create_course(course_name, config["description"])
        for topic_name, subtopics in config["topics"].items():
            topic = create_topic(course["id"], topic_name, difficulty_base=2)
            for sub in subtopics:
                create_subtopic(topic["id"], sub, keywords=[sub.lower()])


if __name__ == "__main__":
    seed_if_empty()
    print("Seed completed.")
