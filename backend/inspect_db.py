import requests

def main():
    base_url = "http://127.0.0.1:8000"
    
    # 1. Login using login/json
    login_res = requests.post(f"{base_url}/api/v1/auth/login/json", json={
        "email": "admin@analyst.ai",
        "password": "admin123"
    })
    if login_res.status_code != 200:
        print("Login failed:", login_res.status_code, login_res.text)
        return
        
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("Logged in successfully!")
    
    # 2. Get datasets
    datasets_res = requests.get(f"{base_url}/api/v1/datasets", headers=headers)
    if datasets_res.status_code != 200:
        print("Failed to get datasets:", datasets_res.status_code, datasets_res.text)
        return
        
    datasets = datasets_res.json()
    print("Datasets:")
    for ds in datasets:
        print(f"Name: {ds['name']}, ID: {ds['id']}, Kind: {ds['kind']}")
        
    ecommerce = next((d for d in datasets if d["name"] == "demo_ecommerce"), None)
    if not ecommerce:
        print("demo_ecommerce not found")
        return
        
    # 3. Post trend query
    trend_res = requests.post(f"{base_url}/api/v1/query", headers=headers, json={
        "question": "Daily revenue trend for the last 12 months.",
        "dataset_id": ecommerce["id"],
        "stream": False
    })
    print("\nTrend Query Response status:", trend_res.status_code)
    if trend_res.status_code == 200:
        data = trend_res.json()
        print("Chart:", data.get("chart"))
        print("Columns:", data.get("columns"))
        print("Rows count:", len(data.get("rows", [])))
        print("First 3 rows:", data.get("rows", [])[:3])
        
    # 4. Post region query
    region_res = requests.post(f"{base_url}/api/v1/query", headers=headers, json={
        "question": "Revenue by region.",
        "dataset_id": ecommerce["id"],
        "stream": False
    })
    print("\nRegion Query Response status:", region_res.status_code)
    if region_res.status_code == 200:
        data = region_res.json()
        print("Chart:", data.get("chart"))
        print("Columns:", data.get("columns"))
        print("Rows count:", len(data.get("rows", [])))
        print("First 3 rows:", data.get("rows", [])[:3])

if __name__ == "__main__":
    main()
