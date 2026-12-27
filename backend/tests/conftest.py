import os,tempfile,uuid
os.environ["DATABASE_URL"]="sqlite:///"+os.path.join(tempfile.gettempdir(),"twiggy-test-"+uuid.uuid4().hex+".db")
os.environ["ORDER_STEP_SECONDS"]="100000"
os.environ["ENABLE_EVAL_TOKEN"]="true"
os.environ.pop("LLM_API_KEY",None)
import pytest
from fastapi.testclient import TestClient
from app.main import app
@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:yield c
@pytest.fixture
def guest(client):
    def make(**profile):
        data={"city":"Bengaluru","diet":"veg",**profile}
        r=client.post("/api/eval/token",json=data)
        assert r.status_code==200,r.text
        return {"Authorization":"Bearer "+r.json()["token"]}
    return make
