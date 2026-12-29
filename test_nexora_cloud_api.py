import os, tempfile, unittest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from nexora_cloud_api import app, state
class API(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"NEXORA_USER_TOKEN":"test-token","NEXORA_USER_ID":"owner","NEXORA_PROVIDER_URL":"https://example.invalid/v1","NEXORA_PROVIDER_KEY":"test-key","NEXORA_PROVIDER_MODEL":"test-model"},clear=False)
        self.env.start()
        self.tmp=tempfile.TemporaryDirectory()
        self.path=state.path
        state.__init__(self.tmp.name+"/state.db")
        self.client=TestClient(app)
        self.auth={"Authorization":"Bearer test-token"}
    def tearDown(self):
        self.client.close()
        state.path=self.path
        self.tmp.cleanup()
        self.env.stop()
    def test_auth_and_health(self):
        self.assertEqual(self.client.get("/health").status_code,200)
        self.assertEqual(self.client.get("/assistants").status_code,401)
        self.assertEqual(self.client.get("/assistants",headers={"Authorization":"Bearer wrong"}).status_code,401)
        self.assertEqual(len(self.client.get("/assistants",headers=self.auth).json()["assistants"]),6)
    def test_selection_and_chat(self):
        self.assertEqual(self.client.put("/devices/phone/assistant",headers=self.auth,json={"agent":"ryan"}).json(),{"agent":"ryan"})
        self.assertEqual(self.client.get("/devices/laptop/assistant",headers=self.auth).json(),{"agent":"nexora"})
        with patch("nexora_cloud_api.RemoteBrain.reply",new_callable=AsyncMock,return_value="Hello") as reply:
            r=self.client.post("/devices/phone/chat",headers=self.auth,json={"message":"Hi"})
            self.assertEqual(r.json(),{"agent":"ryan","reply":"Hello"})
            self.assertEqual(reply.await_args.args[0][-1],{"role":"user","content":"Hi"})
        self.assertEqual([x["content"] for x in state.history("owner","ryan")],["Hi","Hello"])
    def test_history(self):
        state.append("owner","nexora","user","saved")
        self.assertEqual(self.client.get("/devices/phone/history").status_code,401)
        r=self.client.get("/devices/phone/history",headers=self.auth)
        self.assertEqual(r.json()["messages"][0]["content"],"saved")
        self.assertEqual(self.client.get("/devices/phone/history?limit=101",headers=self.auth).status_code,400)
    def test_invalid_and_failure(self):
        self.assertEqual(self.client.put("/devices/phone/assistant",headers=self.auth,json={"agent":"invalid"}).status_code,400)
        self.assertEqual(self.client.post("/devices/phone/chat",headers=self.auth,json={"message":" "}).status_code,422)
        with patch("nexora_cloud_api.RemoteBrain.reply",new_callable=AsyncMock,side_effect=RuntimeError("offline")):
            self.assertEqual(self.client.post("/devices/phone/chat",headers=self.auth,json={"message":"Hi"}).status_code,502)
        self.assertEqual(state.history("owner","nexora"),[])
if __name__=="__main__": unittest.main()
