import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager



def run_bot():
    print(" A iniciar ...")

    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    wait = WebDriverWait(driver, 20)

    try:
        
        landing = "https://madeinportugal.store/"
        print(f" [BOT] A aceder a {landing}...")
        driver.get(landing)

       
        print(" [BOT] A procurar o link Admin...")
        time.sleep(3)
        admin_link = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//a[contains(text(),'Admin')]")
        ))

        print(" [BOT] A abrir página de administração...")
        admin_link.click()

        # mudar de aba
        driver.switch_to.window(driver.window_handles[-1])
        print(" [BOT] Aba de reviews aberta.")

       
        print(" [BOT] A clicar em 'Check All'...")
        check_all = wait.until(EC.element_to_be_clickable((By.ID, "analyzeAll")))
        check_all.click()

       
        print(" [BOT] A aguardar a conclusão da análise...")
        try:
            WebDriverWait(driver, 60).until(EC.alert_is_present())
            alert = driver.switch_to.alert
            print(f" [BOT] Alerta recebido: '{alert.text}'")
            alert.accept()
        except TimeoutException:
            print(" [BOT] Nenhum alerta recebido — a prosseguir mesmo assim .")

        print(" [BOT] Check All concluído!")

        time.sleep(4)

    except Exception as e:
        print(f"❌ Erro: {e}")

    finally:
        driver.quit()


if __name__ == "__main__":
    run_bot()
