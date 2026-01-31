# taskpy

## Scrapers (CSV Generation)
- Movies (Threads): Run [multithreadingg.py](multithreadingg.py) to generate [movies.csv](movies.csv).
- Movies (Async): Run [movies_async.py](movies_async.py) to generate [movies_async.csv](movies_async.csv).
- Quotes (Async + CSS): Run [async_scraper.py](async_scraper.py) to generate [resultados.csv](resultados.csv).

### Setup
- Install dependencies:
	- Windows PowerShell:
		```powershell
		python -m venv .venv
		.\.venv\Scripts\Activate.ps1
		pip install -r requierements.txt
		```

### Usage
- Generate CSVs:
	- Threads (IMDB Most Popular):
		```powershell
		python multithreadingg.py
		```
	- Async (IMDB Most Popular):
		```powershell
		python movies_async.py
		```
	- Async (Quotes site):
		```powershell
		python async_scraper.py
		```

Outputs will be saved at the repository root.
