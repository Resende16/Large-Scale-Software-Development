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

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=options
    )
    wait = WebDriverWait(driver, 20)

    try:
        # ======================================================
        # 1) ACEDER À LANDING PAGE
        # ======================================================
        landing = "https://madeinportugal.store/"
        print(f" [BOT] A aceder a {landing}...")
        driver.get(landing)

        # ======================================================
        # 2) CLICAR NO LINK "ADMIN" QUE ABRE EM NOVA ABA
        # ======================================================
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

        # ======================================================
        # 3) CLICAR "CHECK ALL"
        # ======================================================
        print(" [BOT] A clicar em 'Check All'...")
        check_all = wait.until(EC.element_to_be_clickable((By.ID, "analyzeAll")))
        check_all.click()

        # ======================================================
        # 4) ESPERAR PELO ALERTA DE CONCLUSÃO
        # ======================================================
        print(" [BOT] A aguardar a conclusão da análise...")
        try:
            WebDriverWait(driver, 60).until(EC.alert_is_present())
            alert = driver.switch_to.alert
            print(f" [BOT] Alerta recebido: '{alert.text}'")
            alert.accept()
        except TimeoutException:
            print(" [BOT] Nenhum alerta recebido — a prosseguir mesmo assim.")

        time.sleep(1)

        # ======================================================
        # 5) REMOVER REVIEWS SPAM / MALICIOUS
        # ======================================================
        print(" [BOT] A iniciar verificação e remoção final...")

        while True:
            removed_any = False

            reviews = driver.find_elements(By.CSS_SELECTOR, "div.review")

            for review in reviews:
                try:
                    review_id = review.get_attribute("data-id")
                except:
                    continue

                # flags estão fora da review!
                flag_selector = (
                    f"#flags-{review_id} .flag.spam, "
                    f"#flags-{review_id} .flag.malicious"
                )
                flags = driver.find_elements(By.CSS_SELECTOR, flag_selector)

                if flags:
                    print(f" [BOT] Review ID {review_id} marcada como Spam/Malicious → A remover!")
                    removed_any = True

                    try:
                        btn = review.find_element(By.CSS_SELECTOR, "button[data-action='remove']")
                    except:
                        print("    Botão de remover não encontrado!")
                        continue

                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
                    time.sleep(0.3)
                    btn.click()

                    try:
                        WebDriverWait(driver, 10).until(EC.alert_is_present())
                        alert = driver.switch_to.alert
                        alert.accept()
                        print("   -> Removida com sucesso.")
                    except:
                        print("   -> ERRO: Alerta de confirmação não encontrado.")

                    time.sleep(0.6)
                    break  # DOM mudou, recarregar a lista

            if not removed_any:
                print("[BOT] Todas as reviews spam/malicious foram removidas!")
                break

        time.sleep(6)

    except Exception as e:
        print(f" Erro: {e}")

    finally:
        driver.quit()


if __name__ == "__main__":
    run_bot()
