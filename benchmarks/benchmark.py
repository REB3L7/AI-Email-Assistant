import csv
import math
import statistics
import time

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from email_analyzer import analyze_email


EMAILS = {
    "short": """
Hi Alex,

Please submit the updated sales report by Friday
at 3 PM and confirm once it has been uploaded.

Thanks,
Jordan
""",

    "medium": """
Subject: Brand Partnership Opportunity

Hi Alex,

We would love to collaborate with you on our
upcoming lifestyle campaign.

We are offering $4,500 for two Instagram Reels,
three Instagram Stories, and one TikTok video.

Please confirm your interest by December 10.
Creative concepts are due December 14, and final
content must be submitted by December 19.

We also require 30 days of advertising usage rights
and 14 days of category exclusivity.

Please send your media kit and availability.

Best,
Jessica
""",

    "long": """
Subject: Quarterly Analytics Project Update

Hi Team,

Following our leadership meeting, we have several
deliverables to complete before the quarterly review.

The data engineering team must validate the customer
and transaction datasets by Monday at 12 PM.

The analytics team should update revenue dashboards,
customer retention metrics, and regional performance
reports by Wednesday at 3 PM.

Please investigate discrepancies between the source
database and the reporting platform. Document any
missing records, duplicate transactions, or unexpected
changes in revenue.

The infrastructure team must review cloud resource
usage and provide a cost optimization proposal.

All department leads should submit their final
documentation by Thursday at 5 PM.

The executive presentation is scheduled for Friday
at 10 AM. Please notify the project manager of any
potential delays or dependencies.

The budget for additional infrastructure resources
is $12,000, subject to management approval.

Please confirm receipt and provide an update on
your assigned responsibilities.

Thanks,
Project Management Office
""" * 3
}

RUNS_PER_CATEGORY = 5
REQUEST_DELAY = 5

REQUIRED_FIELDS = {
    "summary",
    "action_items",
    "deadlines",
    "priority",
    "category",
    "suggested_reply"
}


def main():
    results = []

    total = len(EMAILS) * RUNS_PER_CATEGORY

    print(f"\nStarting benchmark: {total} live requests\n")

    for category, email in EMAILS.items():
        for run in range(1, RUNS_PER_CATEGORY + 1):

            start = time.perf_counter()

            row = {
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "category": category,
                "run": run,
                "input_characters": len(email),
                "success": False,
                "model": "",
                "complete_response": False,
                "latency_seconds": 0,
                "error": ""
            }

            try:
                result = analyze_email(email)

                row["success"] = True
                row["model"] = result.get("model", "unknown")
                row["complete_response"] = (
                    REQUIRED_FIELDS.issubset(result)
                )

            except Exception as exc:
                row["error"] = type(exc).__name__

            row["latency_seconds"] = round(
                time.perf_counter() - start, 4
            )

            results.append(row)

            print(
                f"{category.upper():8} "
                f"Run {run}/{RUNS_PER_CATEGORY} | "
                f"{row['latency_seconds']:.2f}s | "
                f"{'SUCCESS' if row['success'] else 'FAILED'} | "
                f"{row['model'] or row['error']}"
            )

            if len(results) < total:
                time.sleep(REQUEST_DELAY)

    successful = [
        row for row in results if row["success"]
    ]

    latencies = sorted(
        row["latency_seconds"] for row in successful
    )

    print("\n===== BENCHMARK RESULTS =====")

    print(f"Total requests: {total}")
    print(f"Successful requests: {len(successful)}")
    print(f"Failed requests: {total - len(successful)}")
    print(f"Success rate: {len(successful) / total:.2%}")

    if latencies:
        p95 = latencies[
            math.ceil(0.95 * len(latencies)) - 1
        ]

        print(f"Average latency: {statistics.mean(latencies):.2f}s")
        print(f"Median latency: {statistics.median(latencies):.2f}s")
        print(f"P95 latency: {p95:.2f}s")
        print(f"Fastest response: {min(latencies):.2f}s")
        print(f"Slowest response: {max(latencies):.2f}s")

        complete = sum(
            row["complete_response"] for row in successful
        )

        print(
            f"Response completeness: "
            f"{complete / len(successful):.2%}"
        )

    print("\n===== MODEL USAGE =====")

    for model, count in Counter(
        row["model"] for row in successful
    ).items():
        print(f"{model}: {count}")

    print("\n===== PERFORMANCE BY INPUT SIZE =====")

    for category in EMAILS:
        subset = [
            row["latency_seconds"]
            for row in successful
            if row["category"] == category
        ]

        if subset:
            print(
                f"{category.capitalize()}: "
                f"{statistics.mean(subset):.2f}s average "
                f"({len(subset)}/{RUNS_PER_CATEGORY} successful)"
            )
        else:
            print(f"{category.capitalize()}: No successful requests")

    output = Path("benchmarks/results.csv")

    with output.open("w", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )
        writer.writeheader()
        writer.writerows(results)

    print(f"\nResults saved to {output}")


if __name__ == "__main__":
    main()
