import os

import requests
from dotenv import load_dotenv
from requests.auth import HTTPBasicAuth

JUMPSELLER_API_LOGIN = os.getenv("JUMPSELLER_API_LOGIN")
JUMPSELLER_API_TOKEN = os.getenv("JUMPSELLER_API_TOKEN")
API_CUSTOMER_URL = 'https://api.jumpseller.com/v1/customers.json'
API_PRODUCT_URL = 'https://api.jumpseller.com/v1/products/{id}.json'

all_customers = {}


def get_prefetched_customer_info(customer_id):
    customer = all_customers.get(customer_id)
    if not customer:
        return None
    return {
        "id": customer.get("id", ""),
        "fullname": customer.get("fullname", ""),
        "email": customer.get("email", ""),
    }


def get_customer_info_by_id(customer_id):
    print(f"Fetching customer info for ID: {customer_id}")
    customer = get_prefetched_customer_info(customer_id)
    print(f"Prefetched customer: {customer}")
    if not customer:
        get_all_customers()
        customer = get_prefetched_customer_info(customer_id)
        print(f"Prefetched customer afte: {customer}")
    return customer


def get_all_customers():
    # direct fallback if no credentials
    if not JUMPSELLER_API_LOGIN or not JUMPSELLER_API_TOKEN:
        print("Jumpseller API credentials not set.")
        return None
    try:
        resp = requests.get(API_CUSTOMER_URL,
                            auth=HTTPBasicAuth(JUMPSELLER_API_LOGIN, JUMPSELLER_API_TOKEN), timeout=60)
        if resp.status_code != 200:
            return None
        data = resp.json()
        # print(f"Customers data fetched: {data}")
        for item in data:
            c = item.get("customer", {})
            customer = {
                "id": c.get("id", ""),
                "fullname": c.get("fullname", ""),
                "email": c.get("email", ""),
            }
            all_customers.setdefault(c.get("id"), customer)
    except Exception as e:
        print(f"Error fetching customers from Jumpseller API: {e}")
    return all_customers


def load_env_variables():
    global JUMPSELLER_API_LOGIN, JUMPSELLER_API_TOKEN
    load_dotenv()
    JUMPSELLER_API_LOGIN = os.getenv("JUMPSELLER_API_LOGIN")
    JUMPSELLER_API_TOKEN = os.getenv("JUMPSELLER_API_TOKEN")
    if not JUMPSELLER_API_LOGIN or not JUMPSELLER_API_TOKEN:
        print("Warning: Jumpseller API credentials are not set in environment variables.")
    else:
        print("Jumpseller API credentials loaded.")


def get_product_info_by_id(product_id):
    if not JUMPSELLER_API_LOGIN or not JUMPSELLER_API_TOKEN:
        print("Jumpseller API credentials not set.")
        return None
    url = API_PRODUCT_URL.format(id=product_id)
    try:
        resp = requests.get(url,
                            auth=HTTPBasicAuth(JUMPSELLER_API_LOGIN, JUMPSELLER_API_TOKEN), timeout=60)
        if resp.status_code != 200:
            return None
        data = resp.json()
        product_data = data.get("product", {})
        product = {
            "id": product_data.get("id", ""),
            "name": product_data.get("name", "")
        }
        return product
    except Exception as e:
        print(f"Error fetching product from Jumpseller API: {e}")
    return None

def initialize_module():
    load_env_variables()
    get_all_customers()


initialize_module()

if __name__ == '__main__':
    initialize_module()
    print("Module initialized.")
    # print(f"Total customers fetched: {len(all_customers)}")
    # print(f"Sample customer data: {list(all_customers.items())[:5]}")
    # print(get_customer_info_by_id(32862972))
    # print(get_customer_info_by_id(99918005446))
    #
    print("-----")
    print("Testing product fetch:")
    print(get_product_info_by_id(32863497))

# Initialize module by loading environment variables and fetching all customers