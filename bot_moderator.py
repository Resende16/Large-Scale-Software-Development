import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoAlertPresentException
from webdriver_manager.chrome import ChromeDriverManager

def run_bot():
    print(" A iniciar ...")

    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    wait = WebDriverWait(driver, 15)

    try:
        url = "https://dsle-review-moderation-tgeh3qkjeq-ew.a.run.app/"
        print(f" [BOT] A aceder a {url}...")
        driver.get(url)

        print(" [BOT] A clicar em 'Check All'...")
        check_all_btn = wait.until(EC.element_to_be_clickable((By.ID, "analyzeAll")))
        check_all_btn.click()

        print(" [BOT] A aguardar que a análise termine (à espera do Alert)...")
        try:
            WebDriverWait(driver, 30).until(EC.alert_is_present())
            alert = driver.switch_to.alert
            print(f" [BOT] Alerta recebido: '{alert.text}'")
            alert.accept() 
            time.sleep(1)
        except TimeoutException:
            print(" [BOT] Tempo excedido à espera do alerta de conclusão. A prosseguir mesmo assim...")

        xpath_bad_reviews = "//div[contains(@class, 'review') and .//div[contains(@class, 'flag') and (contains(@class, 'spam') or contains(@class, 'malicious'))]]//button[@data-action='remove']"

        while True:
            bad_buttons = driver.find_elements(By.XPATH, xpath_bad_reviews)
            
            if not bad_buttons:
                print("✅ [BOT] Não foram encontradas mais reviews maliciosas para remover.")
                break
            
            btn = bad_buttons[0] 
            review_id = btn.get_attribute("data-id")
            
            print(f" [BOT] A remover Review ID: {review_id} (Detetado Spam/Malicious)...")
            
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
            time.sleep(0.5) 
            btn.click()

            try:
                WebDriverWait(driver, 5).until(EC.alert_is_present())
                confirm_alert = driver.switch_to.alert
                confirm_alert.accept() 
                print("   -> Removido com sucesso.")
                time.sleep(1)
            except NoAlertPresentException:
                print("   erro")

        print(" [BOT] Trabalho concluído!")
        time.sleep(5)

    except Exception as e:
        print(f" Erro: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    run_bot()