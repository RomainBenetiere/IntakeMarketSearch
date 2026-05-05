import asyncio
import sys
import os
sys.path.append(os.getcwd())
from app.services import perplexity_service

async def main():
    try:
        print("Running quick research...")
        res = await perplexity_service.quick_research("Test prompt", ["query 1"])
        print("Success:", res)
    except Exception as e:
        import traceback
        traceback.print_exc()

asyncio.run(main())
