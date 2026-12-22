import random
from datetime import datetime, timedelta, timezone

HEADLINES = {
    "Technology": [
        "New innovation is reshaping the technology landscape",
        "Researchers unveil a promising digital breakthrough",
        "Startups turn to smarter tools to solve everyday problems",
        "The next wave of computing is gaining momentum"
    ],
    "Business": [
        "Markets show fresh movement as businesses prepare for change",
        "Small businesses explore new ways to reach customers",
        "Industry leaders discuss the future of digital commerce",
        "New investment trends put emerging companies in focus"
    ],
    "Science": [
        "Scientists report progress in a major research effort",
        "New study offers fresh insight into the natural world",
        "Researchers test a cleaner approach to everyday technology",
        "A new discovery opens questions for future studies"
    ],
    "Sports": [
        "Teams prepare for a decisive weekend of competition",
        "Young athletes draw attention with impressive performances",
        "Coaches focus on strategy ahead of the next fixtures",
        "Fans look ahead to a packed sporting calendar"
    ],
    "World": [
        "Global leaders meet to discuss shared priorities",
        "Communities develop new responses to local challenges",
        "International cooperation remains in focus this week",
        "A developing story draws attention across regions"
    ]
}

SOURCES = ["The Daily Brief", "City Journal", "Global Desk", "The News Wire", "Morning Report"]
LOCATIONS = ["Hyderabad", "Mumbai", "Delhi", "Bengaluru", "Chennai", "New York", "London"]

def generate_news(category="All"):
    categories = list(HEADLINES.keys())
    chosen_category = random.choice(categories) if category == "All" else category
    if chosen_category not in HEADLINES:
        chosen_category = random.choice(categories)

    headline = random.choice(HEADLINES[chosen_category])
    location = random.choice(LOCATIONS)
    minutes_ago = random.randint(1, 720)
    published = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)

    return {
        "headline": f"{headline} in {location}",
        "category": chosen_category,
        "source": random.choice(SOURCES),
        "location": location,
        "published_at": published.isoformat(timespec="minutes"),
        "views": random.randint(120, 25000),
        "summary": (
            f"This is a randomly generated synthetic news item for the {chosen_category} category. "
            "It is sample content used to demonstrate API request validation, authentication and rate limiting."
        )
    }

def generate_feed(count=8):
    return [generate_news("All") for _ in range(count)]
