from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
# from bs4 import BeautifulSoup
import getpass
import time
import os
# import re


# urls to use
landing_page = 'https://madeinportugal.store'
login_page = ''
federatedLogin = ''

# credentials
username = "user"
password = "pass"

# start session
browser = webdriver.Chrome()
browser.set_window_position(0, 0)
browser.set_window_size(1024, 768)

def authenticate(): 
    """Login via landing page using the username/password variables."""
    wait = WebDriverWait(browser, 20)

    # Ensure landing page is open
    try:
        if "madeinportugal.store" not in browser.current_url:
            browser.get(landing_page)
            time.sleep(1)
    except Exception:
        browser.get(landing_page)
        time.sleep(1)

    # Click Login
    login_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(text(),'Login')]")))
    browser.execute_script("arguments[0].click();", login_btn)
    time.sleep(1)

    if not username or not password:
        raise ValueError("Set 'username' and 'password' variables at the top of just-test-it.py")

    # Fill credentials
    user_input = wait.until(EC.presence_of_element_located((By.XPATH, "//form//input[1]")))
    user_input.clear()
    user_input.send_keys(username)

    pass_input = wait.until(EC.presence_of_element_located((By.XPATH, "//form//input[2]")))
    pass_input.clear()
    pass_input.send_keys(password)

    # Submit
    submit_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//form//button[@type='submit']")))
    browser.execute_script("arguments[0].click();", submit_btn)
    print("Logging in...")
    time.sleep(3)


def navigate():
    # let's do the login
    browser.get(landing_page)
    authenticate()

    # Spam Moderation flow
    run_moderator_flow()
    go_to_landing_page()
    time.sleep(5)

    # quit
    browser.quit()


def run_moderator_flow():
    # Open user menu -> Admin
    original_window = browser.current_window_handle
    wait = WebDriverWait(browser, 20)
    try:
        user_menu = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[@aria-label='Open user menu']")
        ))
        browser.execute_script("arguments[0].click();", user_menu)
        time.sleep(1)

        admin_opt = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//a[contains(text(),'Admin')]")
        ))
        browser.execute_script("arguments[0].click();", admin_opt)

        # Switch to new tab
        wait.until(lambda d: len(d.window_handles) > 1)
        browser.switch_to.window(browser.window_handles[-1])
        print("[BOT] Admin page opened.")
        time.sleep(2)

        check_all = wait.until(EC.element_to_be_clickable((By.ID, "analyzeAll")))
        browser.execute_script("arguments[0].click();", check_all)
        print("[BOT] Waiting for analysis...")

        try:
            WebDriverWait(browser, 60).until(EC.alert_is_present())
            alert = browser.switch_to.alert
            print(f"[BOT] Alert: {alert.text}")
            alert.accept()
        except TimeoutException:
            print("[BOT] No alert appeared within timeout.")

    except Exception as e:
        print(f"[BOT] Admin flow error: {e}")
    finally:
        # Close admin tab if opened and return to original window
        try:
            if browser.current_window_handle != original_window:
                browser.close()
                browser.switch_to.window(original_window)
        except Exception:
            pass


def go_to_landing_page():
    browser.get(landing_page)
    time.sleep(2)
    
navigate()