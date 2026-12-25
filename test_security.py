import unittest
from unittest.mock import patch
from app.app import app
class SecurityTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
    def test_private_routes(self):
        for path in ["/history","/api/refresh-status","/api/refresh","/history.csv"]:
            self.assertEqual(self.client.get(path).status_code,404)
        self.assertEqual(self.client.post("/api/refresh").status_code,404)
        self.assertIn(b"Back to SpamShield",self.client.get("/missing").data)
        self.assertFalse(app.debug)
    def test_invalid_messages(self):
        for payload in [{},[],{"message":123},{"message":" "}]:
            self.assertEqual(self.client.post("/predict",json=payload).status_code,400)
        self.assertEqual(self.client.post("/predict",data="hello").status_code,415)
        for size in (2001,34000):
            self.assertEqual(self.client.post("/predict",json={"message":"a"*size}).status_code,413)
    def test_rate_limit(self):
        with patch("app.app.predict",return_value={"label":"Ham"}):
            for i in range(21):
                result = self.client.post("/predict",json={"message":"Test"},environ_overrides={"REMOTE_ADDR":"192.0.2.7"})
                self.assertEqual(result.status_code,200 if i<20 else 429)
            self.assertIn("Retry-After",result.headers)
            self.assertEqual(self.client.get("/").status_code,200)
    def test_predictions(self):
        for msg,label in [("Congratulations! You have won £1000. Call now to claim your free prize!","Spam"),("Are we meeting at the library tomorrow evening?","Ham")]:
            response = self.client.post("/predict",json={"message":msg})
            self.assertEqual(response.json["label"],label)
            self.assertEqual(response.headers["Cache-Control"],"no-store")
            self.assertNotIn(msg.encode(),self.client.get("/").data)
