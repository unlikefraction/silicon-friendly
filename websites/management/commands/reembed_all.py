from django.core.management.base import BaseCommand
from websites.models import Website, Keyword
from websites.scraper import scrape_website
from google import genai
from google.genai import types as genai_types
import env
import time


class Command(BaseCommand):
    help = "Scrape and re-embed all verified websites using Gemini Embedding 2"

    def add_arguments(self, parser):
        parser.add_argument("--skip", type=int, default=0, help="Skip first N sites")

    def handle(self, *args, **options):
        client = genai.Client(api_key=env.GEMINI_API_KEY)

        websites = list(Website.objects.filter(verified=True).order_by("id"))
        total = len(websites)
        skip = options["skip"]

        stats = {"entry_point": 0, "scraped": 0, "none": 0, "failed": 0, "embedded": 0}

        for i, w in enumerate(websites, 1):
            if i <= skip:
                continue
            try:
                data = scrape_website(w.url, entry_point=w.siliconfriendly_entry_point or None)

                content_parts = []
                if data["title"]:
                    content_parts.append("Title: " + data["title"])
                if data["meta_description"]:
                    content_parts.append("Meta: " + data["meta_description"])
                if data["content"]:
                    content_parts.append(data["content"])
                if data["schema_description"]:
                    content_parts.append("Schema: " + data["schema_description"])

                page_content = "\n\n".join(content_parts)
                w.page_content = page_content

                embed_text = "\n".join([
                    w.name,
                    data["title"],
                    data["meta_description"],
                    data["content"],
                    data["schema_description"],
                    w.description,
                ]).strip()

                config = genai_types.EmbedContentConfig(
                    task_type="RETRIEVAL_DOCUMENT",
                    output_dimensionality=768,
                )
                res = client.models.embed_content(
                    model="gemini-embedding-2-preview",
                    contents=[embed_text[:8000]],
                    config=config,
                )
                embedding = res.embeddings[0].values

                norm = sum(x * x for x in embedding) ** 0.5
                if norm > 0:
                    embedding = [x / norm for x in embedding]

                w.embedding = embedding
                w.save(update_fields=["page_content", "embedding"])

                stats[data["content_source"]] = stats.get(data["content_source"], 0) + 1
                stats["embedded"] += 1

                source_label = data["content_source"]
                content_len = len(data["content"])
                self.stdout.write(
                    f"[{i}/{total}] {w.url} - {source_label} ({content_len} chars) - embedded"
                )

                time.sleep(0.3)

            except Exception as e:
                stats["failed"] += 1
                self.stdout.write(f"[{i}/{total}] {w.url} - FAILED: {e}")
                continue

        self.stdout.write("\n--- SUMMARY ---")
        self.stdout.write(f"Total: {total}")
        self.stdout.write(f"Processed (skipped {skip}): {total - skip}")
        self.stdout.write(f"Entry point content: {stats.get(entry_point, 0)}")
        self.stdout.write(f"Scraped homepage: {stats.get(scraped, 0)}")
        self.stdout.write(f"No content: {stats.get(none, 0)}")
        self.stdout.write(f"Failed: {stats[failed]}")
        self.stdout.write(f"Successfully embedded: {stats[embedded]}")
