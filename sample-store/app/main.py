from fastapi import FastAPI
from festiveguard import FestiveGuardMiddleware
import time

app = FastAPI()

app.add_middleware(
    FestiveGuardMiddleware,
    project_id="festive-store",
    api_key="local-dev-key"
)


@app.get("/")
def home():
    return {"message": "Welcome to the Christmas Store!"}

@app.get("/slow-checkout")
def slow_checkout():
    time.sleep(1.5)

    return {
        "message": "Checkout completed",
        "status": "success",
        "processing_time": "1.5 seconds"
    }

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