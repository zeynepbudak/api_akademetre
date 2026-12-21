# Akademetre API Client: Fruit and Vegetable Prices

A small Python client that downloads fruit and vegetable price data of the Turkish Ministry of Trade from the [Akademetre](https://api.akademetre.com) API, and saves it as CSV files for analysis.

## What it does

| Mode | Query | Example use |
|---|---|---|
| `family` | All products of a family, such as `DOMATES` (tomato) or `ELMA` (apple) | Weekly prices from 2018 to 2022 |
| `barcode` | Single products by barcode (118 products) | Daily prices for one month, or the last 7 days |
| `combine` | Merges several downloaded CSV files into one, without duplicates | Build one table from monthly downloads |

The client reuses one HTTP session, retries failed requests and keeps the query (product and date) in each row.

## Setup

An API key from Akademetre is needed. The key is read from an environment variable, so it is never stored in the code or in the repository:

```bash
pip install -r requirements.txt
export AKADEMETRE_API_KEY="your-key"
```

## Usage

```bash
# Weekly prices of all product families from 2018 to mid-2022
python akademetre_client.py family --start 2018-01-01 --end 2022-06-17 --step 7 --output data/by_family.csv

# Daily prices of all barcodes for May 2021
python akademetre_client.py barcode --start 2021-05-01 --end 2021-05-31 --output data/by_barcode_2021_05.csv

# Prices of the last 7 days
python akademetre_client.py barcode --last-days 7 --output data/by_barcode_last_week.csv

# Combine all barcode files into one table
python akademetre_client.py combine --pattern "data/by_barcode_*.csv" --output data/all_barcodes.csv
```

## Tech stack

Python, requests, pandas
