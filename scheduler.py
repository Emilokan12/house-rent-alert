from apscheduler.schedulers.background import BackgroundScheduler
from model import save_property
from scraper import scrape_pages
from notifiers import notify_new

URLS = [
    "https://propertypro.ng/property-for-rent/flat-apartment",
]

scheduler = BackgroundScheduler()

# FUNCTION TO RUN THE SCRAPER AND NOTIFY USERS
def run_job():
    print("Job started")
    saved = 0
    for url in URLS:
        for listing in scrape_pages(url):
            if save_property(listing):
                saved += 1
    sent = notify_new()
    print(f"Job done: {saved} new listings, {sent} alerts sent")


def start():
    scheduler.add_job(run_job, "interval", minutes=30, id="rent_job",
                      max_instances=1, coalesce=True)
    scheduler.start()


def stop():
    scheduler.shutdown(wait=False)