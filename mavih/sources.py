"""Source contracts, deterministic fixtures and safe Olist archive import."""

import csv
import hashlib
import json
import random
import shutil
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from zipfile import ZipFile

SEED = 42
DEMO_MARKER = ".mavih-demo"
MANIFEST = ".mavih-olist.json"
MAX_CSV_BYTES = 256 * 1024**2
OLIST_URL = "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce"
PREFIX = "olist_"
SUFFIX = "_dataset.csv"
# Column types are applied in Silver. The first entry is the business key.
CONTRACT = {
    "customers": {
        "customer_id": "varchar",
        "customer_unique_id": "varchar",
        "customer_city": "varchar",
        "customer_state": "varchar",
    },
    "orders": {
        "order_id": "varchar",
        "customer_id": "varchar",
        "order_status": "varchar",
        "order_purchase_timestamp": "timestamp",
        "order_approved_at": "timestamp",
        "order_delivered_carrier_date": "timestamp",
        "order_delivered_customer_date": "timestamp",
        "order_estimated_delivery_date": "timestamp",
    },
    "order_items": {
        "order_id": "varchar",
        "order_item_id": "integer",
        "product_id": "varchar",
        "seller_id": "varchar",
        "price": "decimal(18,2)",
        "freight_value": "decimal(18,2)",
    },
    "products": {"product_id": "varchar", "product_category_name": "varchar"},
    "sellers": {"seller_id": "varchar", "seller_city": "varchar", "seller_state": "varchar"},
    "order_payments": {
        "order_id": "varchar",
        "payment_sequential": "integer",
        "payment_type": "varchar",
        "payment_installments": "integer",
        "payment_value": "decimal(18,2)",
    },
    "order_reviews": {
        "review_id": "varchar",
        "order_id": "varchar",
        "review_score": "integer",
        "review_creation_date": "timestamp",
        "review_answer_timestamp": "timestamp",
    },
}
OLIST_CONTRACT = {
    **CONTRACT,
    "customers": {**CONTRACT["customers"], "customer_zip_code_prefix": "integer"},
    "sellers": {**CONTRACT["sellers"], "seller_zip_code_prefix": "integer"},
    "products": {
        **CONTRACT["products"],
        "product_name_lenght": "integer",
        "product_description_lenght": "integer",
        "product_photos_qty": "integer",
        "product_weight_g": "double",
        "product_length_cm": "double",
        "product_height_cm": "double",
        "product_width_cm": "double",
    },
    "order_items": {**CONTRACT["order_items"], "shipping_limit_date": "timestamp"},
    "geolocation": {
        "geolocation_zip_code_prefix": "integer",
        "geolocation_lat": "double",
        "geolocation_lng": "double",
        "geolocation_city": "varchar",
        "geolocation_state": "varchar",
    },
    "category_translation": {"product_category_name": "varchar", "product_category_name_english": "varchar"},
}

KEYS = {
    "order_items": ("order_id", "order_item_id"),
    "order_payments": ("order_id", "payment_sequential"),
    "order_reviews": ("review_id", "order_id"),
    "geolocation": tuple(OLIST_CONTRACT["geolocation"]),
}
CATEGORIES = {
    "cama_mesa_banho": "Cama, mesa e banho",
    "beleza_saude": "Beleza e saúde",
    "esporte_lazer": "Esporte e lazer",
    "informatica_acessorios": "Informática",
    "moveis_decoracao": "Móveis e decoração",
    "utilidades_domesticas": "Utilidades domésticas",
    "relogios_presentes": "Relógios e presentes",
    "telefonia": "Telefonia",
}
LOCATIONS = [
    ("São Paulo", "SP"),
    ("Rio de Janeiro", "RJ"),
    ("Belo Horizonte", "MG"),
    ("Curitiba", "PR"),
    ("Porto Alegre", "RS"),
    ("Salvador", "BA"),
    ("Goiânia", "GO"),
    ("Recife", "PE"),
]


def filename(table):
    if table == "category_translation":
        return "product_category_name_translation.csv"
    return f"{PREFIX}{table}{SUFFIX}"


def validate_header(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        header = next(csv.reader(stream), [])
    missing = set(columns) - set(header)
    if missing or len(header) != len(set(header)):
        raise ValueError(f"Invalid header in {path.name}. Missing: {sorted(missing)}")


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def import_archive(archive: Path, output: Path, *parts: Path):
    """Stage and validate the nine files before replacing any prior import."""
    names = {filename(table): columns for table, columns in OLIST_CONTRACT.items()}
    if (output / DEMO_MARKER).exists() or (archive.is_dir() and (archive / DEMO_MARKER).exists()):
        raise ValueError("Choose a source and destination outside the demo profile")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as staging:
        staged = Path(staging)
        archives = []
        if archive.is_dir() and not parts:
            for name in names:
                path = archive / name
                if not path.is_file():
                    raise ValueError(f"Missing CSVs: {name}")
                if path.stat().st_size > MAX_CSV_BYTES:
                    raise ValueError(f"CSV exceeds size limit: {name}")
                shutil.copyfile(path, staged / name)
        else:
            extracted = set()
            for part in (archive, *parts):
                archives.append(dict(name=part.name, sha256=checksum(part)))
                with ZipFile(part) as zipped:
                    for info in zipped.infolist():
                        name = Path(info.filename).name
                        if name not in names or info.is_dir():
                            continue
                        if name in extracted:
                            raise ValueError(f"Duplicate ZIP member: {name}")
                        if info.file_size > MAX_CSV_BYTES:
                            raise ValueError(f"CSV exceeds size limit: {name}")
                        # Reading to EOF validates the ZIP CRC. The contract supplies the output path.
                        with zipped.open(info) as source, (staged / name).open("wb") as target:
                            shutil.copyfileobj(source, target)
                        extracted.add(name)
            if missing := names.keys() - extracted:
                raise ValueError(f"Missing CSVs: {', '.join(sorted(missing))}")
        for name, columns in names.items():
            validate_header(staged / name, columns)
        manifest = dict(
            source="olist",
            catalog=OLIST_URL,
            archives=archives,
            files={name: checksum(staged / name) for name in names},
        )
        (staged / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        output.mkdir(parents=True, exist_ok=True)
        for name in [*names, MANIFEST]:
            (staged / name).replace(output / name)
    return manifest


def write_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(rows)


def generate_demo(output: Path, weeks=104):
    """Generate Olist-shaped transactions and varied behavior with no personal data."""
    rng = random.Random(SEED)
    tables = {name: [] for name in CONTRACT}
    products = list(range(96))
    profiles = rng.choices(LOCATIONS, weights=[42, 18, 12, 9, 7, 6, 4, 2], k=4500)
    first = datetime(2023, 1, 2)
    categories = tuple(CATEGORIES)
    tables["products"] = [(f"P{i:03}", categories[i % len(categories)]) for i in products]
    tables["sellers"] = [(f"S{i:02}", *location) for i, location in enumerate(LOCATIONS)]
    order_number = 0
    for week in range(weeks):
        volume = 49 + week // 2 + (29 if week % 52 in range(45, 51) else 0) + rng.randint(-11, 11)
        for _ in range(volume):
            order_number += 1
            order_id = f"O{order_number:06}"
            customer_id = f"C{order_number:06}"
            profile = int(rng.random() ** 1.55 * len(profiles))
            city, state = profiles[profile]
            purchased = first + timedelta(weeks=week, days=rng.randrange(7), hours=rng.randrange(8, 22))
            approved = purchased + timedelta(hours=rng.randint(1, 23))
            carrier = approved + timedelta(days=rng.randint(1, 3))
            estimate_days = 10 if state in {"SP", "RJ", "MG"} else 17
            elapsed = max(4, round(rng.gauss(estimate_days - 3, 4)))
            delivered = purchased + timedelta(days=elapsed)
            canceled = rng.random() < 0.035
            estimated = purchased.replace(hour=0) + timedelta(days=estimate_days)
            tables["customers"].append((customer_id, f"U{profile:05}", city, state))
            tables["orders"].append(
                (
                    order_id,
                    customer_id,
                    "canceled" if canceled else "delivered",
                    purchased,
                    approved,
                    None if canceled else carrier,
                    None if canceled else delivered,
                    estimated,
                )
            )
            total = 0
            chosen = int(rng.random() ** 1.7 * len(products))
            for item in range(1, rng.choices([2, 3, 4], [76, 19, 5])[0]):
                product = chosen if item == 1 else (chosen + rng.choice([0, 1, 1, 3, 8, 17])) % len(products)
                price = (4800 + (product % 17) * 945 + rng.randrange(1000)) / 100
                freight = (1200 + rng.randrange(1850)) / 100
                total += price + freight
                tables["order_items"].append(
                    (order_id, item, f"P{product:03}", f"S{product % len(LOCATIONS):02}", price, freight)
                )
            if not canceled:
                payment = rng.choices(["credit_card", "boleto", "voucher", "debit_card"], [71, 19, 7, 3])[0]
                tables["order_payments"].append((order_id, 1, payment, rng.randint(1, 6), round(total, 2)))
                if rng.random() > 0.06:
                    score = rng.choices(
                        [1, 2, 3, 4, 5],
                        [31, 16, 15, 19, 19] if delivered.date() > estimated.date() else [4, 3, 8, 24, 61],
                    )[0]
                    tables["order_reviews"].append(
                        (f"R{order_number:06}", order_id, score, delivered, delivered + timedelta(days=1))
                    )
    output.mkdir(parents=True, exist_ok=True)
    (output / DEMO_MARKER).write_text(f"seed={SEED}\n", encoding="utf-8")
    for name, columns in CONTRACT.items():
        write_csv(output / filename(name), columns, tables[name])
