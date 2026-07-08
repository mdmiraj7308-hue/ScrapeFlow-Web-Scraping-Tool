"""Production smoke test - run against a live deployment URL."""

from __future__ import annotations

import asyncio
import sys
import time

import httpx

TIMEOUT = 180.0


async def main(base_url: str) -> int:
    base = base_url.rstrip("/")
    print(f"Smoke testing {base} ...")

    async with httpx.AsyncClient(base_url=base, timeout=60.0) as client:
        health = await client.get("/api/health")
        if health.status_code != 200:
            print(f"FAIL: /api/health returned {health.status_code}")
            return 1
        print("PASS: /api/health")

        root = await client.get("/")
        if root.status_code != 200 or "root" not in root.text.lower():
            print(f"FAIL: SPA root returned {root.status_code}")
            return 1
        print("PASS: SPA root")

        form = {"url": "https://example.com", "export_format": "xlsx"}
        scrape = await client.post("/api/scrape/url", data=form)
        if scrape.status_code != 200:
            print(f"FAIL: scrape returned {scrape.status_code}: {scrape.text}")
            return 1
        job = scrape.json()
        job_id = job["job_id"]
        print(f"PASS: job started {job_id}")

        deadline = time.monotonic() + TIMEOUT
        while time.monotonic() < deadline:
            status_resp = await client.get(f"/api/jobs/{job_id}")
            status_resp.raise_for_status()
            status = status_resp.json()
            if status["status"] == "completed":
                print("PASS: job completed")
                break
            if status["status"] == "failed":
                print(f"FAIL: job failed: {status.get('error')}")
                return 1
            await asyncio.sleep(2)
        else:
            print("FAIL: job timed out")
            return 1

        download = await client.get(f"/api/jobs/{job_id}/download")
        if download.status_code != 200 or len(download.content) < 100:
            print(f"FAIL: download returned {download.status_code}, size={len(download.content)}")
            return 1
        print(f"PASS: download ({len(download.content)} bytes)")

    print("\nAll production smoke checks passed.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python tests/production_smoke_test.py <BASE_URL>")
        sys.exit(2)
    sys.exit(asyncio.run(main(sys.argv[1])))
