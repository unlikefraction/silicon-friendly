import time

from django.core.management.base import BaseCommand, CommandError

from websites.models import Website
from websites.tasks import generate_website_embedding


class Command(BaseCommand):
    help = "Make missing search data (embedding, keywords) again, slowly, one website after the other."

    def add_arguments(self, parser):
        parser.add_argument("--run", action="store_true", help="really do it; without this it only counts")
        parser.add_argument("--limit", type=int, default=0, help="at most this many websites")
        parser.add_argument("--pause", type=float, default=5, help="seconds between two websites")
        parser.add_argument("--stop-after", type=int, default=3, help="stop after this many failures in a row")

    def handle(self, *args, **options):
        ids = list(Website.objects.missing_search_data().order_by("id").values_list("id", flat=True))
        self.stdout.write(f"Websites with missing search data: {len(ids)}")
        if options["limit"]:
            ids = ids[:options["limit"]]
        if not options["run"]:
            self.stdout.write("Only counted. Add --run to make it.")
            return

        done = failed = in_a_row = 0
        for n, website_id in enumerate(ids, 1):
            result = generate_website_embedding(website_id)
            if result and result["failed"]:
                failed += 1
                in_a_row += 1
            else:
                done += 1
                in_a_row = 0
            if in_a_row >= options["stop_after"]:
                raise CommandError(f"Stopped after {in_a_row} failures in a row. Done: {done}, failed: {failed}. The log says why.")
            if n % 20 == 0:
                self.stdout.write(f"{n} of {len(ids)}: done {done}, failed {failed}")
            if n < len(ids):
                time.sleep(options["pause"])
        self.stdout.write(f"Finished. Done: {done}, failed: {failed}")
