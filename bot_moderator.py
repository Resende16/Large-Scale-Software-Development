import time
import os
from dotenv import load_dotenv

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager


def remove_overlays(driver):
    """Remove qualquer popup ou overlay que esteja a bloquear cliques."""
    try:
        driver.execute_script("""
            let overlays = document.querySelectorAll('div.fixed.inset-0.z-50, .overlay, .modal, .backdrop');
            overlays.forEach(o => o.remove());
        """)
        time.sleep(0.4)
    except:
        pass


def run_bot():
    print(" BOT a iniciar...")

    # Carregar variáveis do .env
    load_dotenv()
    USERNAME = os.getenv("EMAIL")       # usa o EMAIL do .env como username
    PASSWORD = os.getenv("PASSWORD")

    if not USERNAME or not PASSWORD:
        print("❌ ERRO: EMAIL/PASSWORD não definidos no .env")
        return

    # Setup Chrome
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )

    wait = WebDriverWait(driver, 20)

    try:
        # ======================================================
        # 1) Abrir landing page
        # ======================================================
        driver.get("https://madeinportugal.store/")
        time.sleep(3)
        remove_overlays(driver)

        # ======================================================
        # 2) Clicar no botão Login
        # ======================================================
        print("[BOT] A clicar no botão Login...")
        login_btn = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//button[contains(text(),'Login')]")
        ))

        driver.execute_script("arguments[0].click();", login_btn)
        time.sleep(2)

        #Para funcionar o login tem de ser adicionado um .env com EMAIL e PASSWORD DESTE TIPO:
        #exemplo:
        #EMAIL=madeinportugalds@gmail.com
        #PASSWORD=

        print("[BOT] A preencher formulário de login...")

        # Username = 1º input do form
        username_input = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//form//input[1]")
        ))
        username_input.clear()
        username_input.send_keys(USERNAME)

        time.sleep(2)

        # Password = 2º input do form
        password_input = wait.until(EC.presence_of_element_located(
            (By.XPATH, "//form//input[2]")
        ))
        password_input.clear()
        password_input.send_keys(PASSWORD)
        
        time.sleep(2)
        # Clicar no botão Sign in
        submit_btn = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//form//button[@type='submit']")
        ))
        driver.execute_script("arguments[0].click();", submit_btn)
        print("[BOT] Login submetido.")

        time.sleep(4)

        
        print("[BOT] A abrir menu do utilizador...")

        user_menu = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[@aria-label='Open user menu']")
        ))
        driver.execute_script("arguments[0].click();", user_menu)
        time.sleep(3)

        print("[BOT] A clicar em Admin...")

        admin_opt = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//a[contains(text(),'Admin')]")
        ))
        driver.execute_script("arguments[0].click();", admin_opt)

        # mudar para o novo separador
        driver.switch_to.window(driver.window_handles[-1])
        print("[BOT] Página admin aberta.")


        check_all = wait.until(EC.element_to_be_clickable((By.ID, "analyzeAll")))
        driver.execute_script("arguments[0].click();", check_all)

        print("[BOT] A aguardar análise...")
        try:
            WebDriverWait(driver, 60).until(EC.alert_is_present())
            alert = driver.switch_to.alert
            print(f"[BOT] Alerta recebido: {alert.text}")
            alert.accept()
        except:
            print("[BOT] Nenhum alerta apareceu.")

        print("[BOT] ✔ Check All concluído.")

        time.sleep(5)

    except Exception as e:
        print(f" Erro inesperado: {e}")

    finally:
        driver.quit()


if __name__ == "__main__":
    run_bot()
