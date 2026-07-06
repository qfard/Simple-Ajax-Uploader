"""Generates a Google Shopping product feed (RSS 2.0 + g: namespace) for tire
inventory read from SQL Server. Configure via .env (see .env.example) and
sql/tire_feed_query.sql.
"""
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from xml.dom import minidom

import pyodbc
from dotenv import load_dotenv

GOOGLE_NS = "http://base.google.com/ns/1.0"
ET.register_namespace("g", GOOGLE_NS)

REQUIRED_COLUMNS = ["id", "title", "description", "link", "image_link", "price", "availability"]


def load_query(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def fetch_products(conn_str, query):
    with pyodbc.connect(conn_str) as conn:
        cursor = conn.cursor()
        cursor.execute(query)
        columns = [col[0].lower() for col in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def g_element(parent, tag, value):
    el = ET.SubElement(parent, f"{{{GOOGLE_NS}}}{tag}")
    el.text = str(value)
    return el


def build_feed(products, store_title, store_link, store_description, default_currency):
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = store_title
    ET.SubElement(channel, "link").text = store_link
    ET.SubElement(channel, "description").text = store_description

    skipped = 0
    for product in products:
        missing = [c for c in REQUIRED_COLUMNS if not product.get(c)]
        if missing:
            print(f"Skipping product {product.get('id', '?')}: missing {missing}", file=sys.stderr)
            skipped += 1
            continue

        try:
            price = f"{float(product['price']):.2f} {product.get('currency') or default_currency}"
        except (TypeError, ValueError):
            print(f"Skipping product {product['id']}: invalid price {product.get('price')!r}", file=sys.stderr)
            skipped += 1
            continue

        item = ET.SubElement(channel, "item")
        g_element(item, "id", product["id"])
        ET.SubElement(item, "title").text = str(product["title"])
        ET.SubElement(item, "description").text = str(product["description"])
        ET.SubElement(item, "link").text = str(product["link"])
        g_element(item, "image_link", product["image_link"])
        g_element(item, "availability", product["availability"])
        g_element(item, "price", price)
        g_element(item, "condition", product.get("condition") or "new")

        if product.get("brand"):
            g_element(item, "brand", product["brand"])

        gtin = product.get("gtin")
        mpn = product.get("mpn")
        if gtin:
            g_element(item, "gtin", gtin)
        if mpn:
            g_element(item, "mpn", mpn)
        if not gtin and not mpn:
            g_element(item, "identifier_exists", "no")

        for idx in range(5):
            key = f"custom_label_{idx}"
            if product.get(key):
                g_element(item, key, product[key])

    return rss, skipped


def write_feed(rss, output_path):
    rough = ET.tostring(rss, encoding="utf-8")
    pretty = minidom.parseString(rough).toprettyxml(indent="  ")
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(pretty)


def main():
    load_dotenv()

    conn_str = os.environ["SQLSERVER_CONN_STR"]
    query_path = os.environ.get("FEED_QUERY_PATH", "sql/tire_feed_query.sql")
    output_path = os.environ.get("FEED_OUTPUT_PATH", "feeds/tires.xml")
    store_title = os.environ.get("STORE_TITLE", "Tire Shop")
    store_link = os.environ.get("STORE_LINK", "https://example.com")
    store_description = os.environ.get("STORE_DESCRIPTION", "Tire product feed")
    default_currency = os.environ.get("DEFAULT_CURRENCY", "USD")

    query = load_query(query_path)
    products = fetch_products(conn_str, query)
    rss, skipped = build_feed(products, store_title, store_link, store_description, default_currency)
    write_feed(rss, output_path)

    written = len(products) - skipped
    timestamp = datetime.now(timezone.utc).isoformat()
    print(f"[{timestamp}] Wrote {written} products to {output_path} ({skipped} skipped)")


if __name__ == "__main__":
    main()
