"""Verify authenticated model metadata and a real Live setup acknowledgement."""

from time import perf_counter

from google.genai import errors

from gemini_probe import ProbeFailure, elapsed, live_config, parser, run


async def probe(client, model, args):
    start = perf_counter()
    try:
        await client.models.get(model=model)
    except errors.APIError as error:
        if error.code != 404:
            raise
        # A Live-only model can be absent from the REST metadata endpoint.
        print("Metadata lookup returned HTTP 404. Checking the Live endpoint directly.")
    else:
        print(f"TESTED: authenticated model metadata received in {elapsed(start)}.")

    start = perf_counter()
    async with client.live.connect(model=model, config=live_config()) as session:
        if session.setup_complete is None:
            raise ProbeFailure("Live setup was not acknowledged.")
        print(f"TESTED: authenticated Live setup acknowledged in {elapsed(start)}.")
    print("TESTED: Live session closed cleanly.")


if __name__ == "__main__":
    raise SystemExit(run(probe, parser(__doc__).parse_args()))
