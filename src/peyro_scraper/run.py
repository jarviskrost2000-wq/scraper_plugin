from .core.orchestrator.orchestrator import Orchestrator

async def scrape(query, adapters):
    try:
        start = Orchestrator()
        for adapter in adapters:
            yield{"success": None, "message":"Scraping adapters", "path":None}
            res = start.run(a=adapter, query=query)
            if not res["success"]:
                return res
        path = start.wrap()
        return{"success": True, "message":"Scrape Complete", "path":path}
    except Exception as e:
        return{"success": False, "message":f"Error when scraping {e}", "path":None}