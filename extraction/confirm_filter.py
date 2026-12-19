"""
Check on one page that the works filter does what extraction_config.yml says. Costs 1 request.
Run inside the spark container: python extraction/confirm_filter.py
"""

from config import load_config
from openalex import OpenAlexClient, works_filter

PAGE_SIZE = 50


def main() -> None:
    config = load_config()
    client = OpenAlexClient(config)
    batch = config.topic_batches()[0]

    page = client.get(
        "/works",
        {
            "filter": works_filter(config, batch),
            "per_page": PAGE_SIZE,
            # authors_count and primary_topic.id are filter-only, so select the objects instead
            "select": "id,publication_date,primary_topic,authorships,is_authors_truncated",
        },
    )
    works = page["results"]

    topics_seen = {work["primary_topic"]["id"].rsplit("/", 1)[-1] for work in works}
    most_authors = max(len(work["authorships"]) for work in works)
    truncated = sum(1 for work in works if work["is_authors_truncated"])
    earliest = min(work["publication_date"] for work in works)

    print(f"corpus={config.corpus}, topics in the first batch: {len(batch)}")
    print(f"works matching the filter: {page['meta']['count']}")
    print(f"works on this page: {len(works)}")
    print(f"primary topics seen: {sorted(topics_seen)}")
    print(f"all inside the batch: {topics_seen <= set(batch)}")
    print(f"most authors on one work: {most_authors} (cap {config.authors_cap})")
    print(f"works with is_authors_truncated: {truncated}")
    print(f"earliest publication_date: {earliest} (start {config.start_date})")
    print(f"requests: {client.requests}, cost about ${client.cost:.4f}")


if __name__ == "__main__":
    main()
