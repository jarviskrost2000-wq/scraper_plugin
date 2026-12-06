from scraper.core.utils.tools import Browser_Tools, Api_Tools, Create_PDF, open_tab
from scraper.core.utils.config import DATA, SCRAPE, fill
import os, json, httpx

with open(DATA/"tag_map.json", "r") as f:
    tag_map = json.load(f)

class Orchestrator:
    async def run(self,a, query):
        try:
            if not query or not adapter:
                return {"success": False, "message": "Feild not nullable"}
            with open(f"{a}.json", "r") as f:
                adapter = json.load(f)
            if adapter["mode"].contains("api"):
                res = await self.Api_Scrape(query=query, adapter=adapter)
            else:
                res = await self.Browser_Scrape(query=query, adapter=adapter)
        except FileNotFoundError:
            return {"message": "Internal File Error", "success":False}
        except Exception as e:
            yield {"message": "Internal Error", "success":False}
            
            
    
    async def Browser_Scrape(query, adapter):
        try:
            async with open_tab(adapter["url"]) as page:
                scrape = Browser_Tools(page)
                for step in adapter["steps"]:
                    method_name = tag_map[step["tag"]]
                    method = getattr(scrape, method_name)
                    await method(**fill(step.get("args", {}), query))
         except Exception as e:
             yield {"message":"Scrape Failed", "success":False}
                    
    async def Api_Scrape(query, adapter):
        try:
            scrape = Api_Tools()
            blob = scrape.extract(query, adapter["url"])
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            scrape.close()
            self.Browser_Scrape(query, adapter)
                
    
    def wrap():
        path = f"{DATA}/{SCRAPE}.jsonl"
        blob = []
        with open(path, "r", ensure_ascii=False) as f:
            for line in f:
                blob.append(json.loads(line))
        pdf = Create_PDF()
        for b in blob:
            pdf.add_section(element=b["element"], body=b["body"])
        summary_path = pdf.save(query)
        return summary_path
        
        
        
    