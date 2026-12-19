"""
Count the works of every configured topic per publication year, to pick the start date.
Costs one request per topic. Run inside the spark container: python extraction/count_works.py
"""

from collections import Counter
from config import load_config
from openalex import OpenAlexClient, works_filter

FIRST_YEAR = 2015


def main() -> None:
    config = load_config()
    client = OpenAlexClient(config)
    by_year: Counter[int] = Counter()
    by_topic: dict[str, int] = {}

    for topic in config.topics:
        # No date filter: group_by gives every year, then the start date is chosen from the table
        result = client.get(
            "/works",
            {
                "filter": works_filter(config, (topic,), since_start=False),
                "group_by": "publication_year",
            },
        )
        years = {int(group["key"]): group["count"] for group in result["group_by"]}
        by_year.update(years)
        by_topic[topic] = sum(
            count for year, count in years.items() if year >= config.start_date.year
        )

    print(f"corpus={config.corpus}, author cap {config.authors_cap}, {len(config.topics)} topics")
    print(f"\n{'year':>6} {'works':>10} {'from this year on':>20}")
    last_year = max(by_year)
    for year in range(FIRST_YEAR, last_year + 1):
        since = sum(count for y, count in by_year.items() if y >= year)
        print(f"{year:>6} {by_year[year]:>10,} {since:>20,}")

    print(f"\nworks per topic from {config.start_date.year} on:")
    for topic, count in sorted(by_topic.items(), key=lambda item: -item[1]):
        print(f"  {topic}  {count:>9,}")
    print(f"\nrequests: {client.requests}, cost about ${client.cost:.4f}")


if __name__ == "__main__":
    main()
