import scrapy
import json
from datetime import datetime


class GetOnBoardSpider(scrapy.Spider):
    name = "getonboard"
    allowed_domains = ["getonbrd.com"]

    categories = [
        "sales",
        "digital-marketing",
        "sysadmin-devops-qa",
    ]

    custom_settings = {
        "ROBOTSTXT_OBEY": False,
        "DOWNLOAD_DELAY": 1.0,
        "USER_AGENT": "AgenteTrabajoBot/1.0 (uso personal)",
    }

    async def start(self):
        for cat in self.categories:
            url = f"https://www.getonbrd.com/api/v0/categories/{cat}/jobs?per_page=10&page=1"
            yield scrapy.Request(url=url, callback=self.parse, meta={"category": cat})

    def parse(self, response):
        data = json.loads(response.text)
        jobs = data.get("data", [])
        for job in jobs:
            attrs = job.get("attributes", {})
            links = job.get("links", {})
            yield {
                "portal": "getonboard",
                "id_externo": job.get("id"),
                "categoria": response.meta["category"],
                "titulo": attrs.get("title"),
                "modalidad": attrs.get("modality"),
                "remoto": attrs.get("remote"),
                "remote_modality": attrs.get("remote_modality"),
                "remote_zone": attrs.get("remote_zone"),
                "countries": attrs.get("countries"),
                "location_cities": attrs.get("location_cities"),
                "location_regions": attrs.get("location_regions"),
                "location_tenants": attrs.get("location_tenants"),
                "salario_min": attrs.get("min_salary"),
                "salario_max": attrs.get("max_salary"),
                "descripcion": attrs.get("description") or "",
                "url": links.get("public_url"),
                "fecha_extraccion": datetime.now().isoformat(),
            }
