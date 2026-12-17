import asyncio
import random
import httpx

BASE_URL = "http://127.0.0.1:8001"


async def make_request(client, endpoint, semaphore):
    async with semaphore:
        try:
            response = await client.get(
                f"{BASE_URL}{endpoint}",
                timeout=10
            )

            print(
                f"{endpoint:<22} "
                f"Status: {response.status_code}"
            )

        except httpx.RequestError as error:
            print(f"Request failed: {error}")


async def generate_phase(
    client,
    phase_name,
    total_requests,
    concurrency,
    failure_probability,
    slow_probability
):
    print(f"\n{'=' * 50}")
    print(f"Starting: {phase_name}")
    print(f"Requests: {total_requests}")
    print(f"{'=' * 50}\n")

    semaphore = asyncio.Semaphore(concurrency)

    tasks = []

    for _ in range(total_requests):

        probability = random.random()

        if probability < failure_probability:
            endpoint = "/checkout-failure"

        elif probability < failure_probability + slow_probability:
            endpoint = "/slow-checkout"

        else:
            endpoint = random.choice([
                "/",
                "/products"
            ])

        tasks.append(
            make_request(client, endpoint, semaphore)
        )

    await asyncio.gather(*tasks)

    print(f"\nCompleted: {phase_name}")


async def main():

    async with httpx.AsyncClient() as client:

        # Phase 1: Normal shopping traffic
        await generate_phase(
            client=client,
            phase_name="NORMAL SHOPPING TRAFFIC",
            total_requests=20,
            concurrency=3,
            failure_probability=0.02,
            slow_probability=0.05
        )

        await asyncio.sleep(3)

        # Phase 2: Christmas sale traffic spike
        await generate_phase(
            client=client,
            phase_name="CHRISTMAS SALE TRAFFIC SPIKE",
            total_requests=100,
            concurrency=20,
            failure_probability=0.25,
            slow_probability=0.20
        )

    # Give the SDK background tasks time to deliver events.
    await asyncio.sleep(3)

    print("\nChristmas traffic simulation completed!")


if __name__ == "__main__":
    asyncio.run(main())