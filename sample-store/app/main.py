from fastapi import FastAPI
from festiveguard import FestiveGuardMiddleware

app = FastAPI()

app.add_middleware(
    FestiveGuardMiddleware,
    project_id="festive-store",
    api_key="local-dev-key"
)


@app.get("/")
def home():
    return {"message": "Welcome to the Christmas Store!"}


@app.get("/products")
def products():
    return {
        "products": [
            {"name": "Christmas Lights", "price": 499},
            {"name": "Winter Hoodie", "price": 999},
            {"name": "Gift Box", "price": 699}
        ]
    }


@app.get("/checkout-failure")
def checkout_failure():
    raise Exception("Payment service unavailable")