from locust import HttpUser, task, between

class AttendanceUser(HttpUser):
    wait_time = between(1, 2)
    @task
    def health_and_events(self):
        self.client.get("/health")
        self.client.get("/api/qr/events")
