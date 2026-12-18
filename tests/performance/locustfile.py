import csv
import os
import random

from functools import lru_cache
from urllib.parse import urlsplit

from gevent.queue import Empty, Queue
from locust import HttpUser, between, events, task
from locust.exception import StopUser


@lru_cache(maxsize=1)
def student_accounts():

    path = os.environ["PERF_STUDENTS_CSV"]

    with open(path, newline="", encoding="utf-8") as file:
        accounts = list(csv.DictReader(file))

    identifiers = [row["identifier"] for row in accounts]

    if not accounts or len(set(identifiers)) != len(accounts):
        raise ValueError("Test accounts must be non-empty and unique.")

    if any(
        not row["identifier"] or not row["password"]
        for row in accounts
    ):
        raise ValueError("Each test account requires credentials.")

    return Queue(items=accounts)


class SmokeUser(HttpUser):

    wait_time = between(0.2, 0.5)

    @task
    def faq(self):

        with self.client.get(
            "/faq",
            allow_redirects=False,
            catch_response=True
        ) as response:

            if (
                response.status_code != 200
                or "Frequently Asked Questions" not in response.text
            ):
                response.failure("FAQ request failed.")


class StudentUser(HttpUser):

    wait_time = between(1, 3)

    def on_start(self):

        self.account = None

        try:
            self.account = student_accounts().get_nowait()

        except (KeyError, ValueError, OSError, Empty):

            self.environment.process_exit_code = 1

            raise StopUser("Missing or insufficient test accounts.")

        with self.client.post(
            "/login",
            data={
                "identifier": self.account["identifier"],
                "password": self.account["password"],
            },
            name="/login",
            allow_redirects=False,
            catch_response=True,
        ) as response:

            login_ok = (
                response.status_code in (302, 303)
                and urlsplit(
                    response.headers.get("Location", "")
                ).path == "/student/dashboard"
            )

            if not login_ok:
                response.failure("Student login failed.")

        if not login_ok:

            self.environment.process_exit_code = 1

            raise StopUser()

    def on_stop(self):

        if self.account is not None:
            student_accounts().put(self.account)

    @task(3)
    def search_courses(self):

        with self.client.get(
            "/courses",
            params={
                "q": random.choice(["CSAI", "MATH", "PHYS"])
            },
            name="/courses?search",
            allow_redirects=False,
            catch_response=True,
        ) as response:

            if (
                response.status_code != 200
                or "Course Catalog" not in response.text
            ):
                response.failure("Course catalogue request failed.")

    @task(2)
    def timetable_and_conflicts(self):

        with self.client.get(
            "/student/timetable",
            allow_redirects=False,
            catch_response=True,
        ) as response:

            if (
                response.status_code != 200
                or "Schedule Draft" not in response.text
            ):
                response.failure("Timetable request failed.")


@events.quitting.add_listener
def check_performance(environment, **kwargs):

    stats = environment.stats.total

    p95 = stats.get_response_time_percentile(0.95)

    print(f"Requests: {stats.num_requests}")
    print(f"Failures: {stats.num_failures}")
    print(f"P95 response time: {p95} ms")

    if not stats.num_requests or stats.num_failures or p95 > 2000:
        environment.process_exit_code = 1
