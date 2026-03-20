# scripts/fetch_supabase.py
import os
import pandas as pd
from supabase import create_client
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

def fetch_all_data(supabase, table_name: str) -> list:
    all_data = []
    page_size = 1000
    offset = 0

    while True:
        response = (
            supabase.table(table_name)
            .select("*")
            .order("recorded_at", desc=False)
            .range(offset, offset + page_size - 1)
            .execute()
        )
        batch = response.data
        all_data.extend(batch)

        print(f"  Fetched {offset + len(batch)} rows so far...")

        if len(batch) < page_size:
            break  # Tidak ada data lagi

        offset += page_size

    return all_data

def fetch_data():
    # Connect ke Supabase
    supabase = create_client(
        os.environ["NEXT_PUBLIC_SUPABASE_URL"],
        os.environ["NEXT_PUBLIC_SUPABASE_PUBLISHABLE_DEFAULT_KEY"]
    )

    print("Fetching data dari Supabase...")

    # Ambil semua data dengan pagination
    raw_data = fetch_all_data(supabase, "sensor_logs_suhu")
    df = pd.DataFrame(raw_data)

    os.makedirs("data/raw/snapshots", exist_ok=True)

    # ✅ File latest — selalu nama sama (ditrack DVC)
    df.to_csv("data/raw/sensor_logs_suhu.csv", index=False)

    # ✅ Snapshot — arsip per tanggal (referensi, tidak ditrack DVC)
    timestamp = datetime.now().strftime("%Y%m%d")
    df.to_csv(f"data/raw/snapshots/sensor_logs_suhu_{timestamp}.csv", index=False)

    print(f"✅ Saved {len(df)} rows total")

if __name__ == "__main__":
    fetch_data()