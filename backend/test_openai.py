import asyncio
import sys
import os
sys.path.append(os.getcwd())
from app.services import openai_service
async def main():
    try:
        print("Running...")
        res = await openai_service.refine_scope("EV Charging", "Europe", "2025", "standard", [])
        print("Result:", res)
    except Exception as e:
        import traceback
        traceback.print_exc()

asyncio.run(main())
