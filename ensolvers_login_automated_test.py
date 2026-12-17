from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service


url = "https://qa-challenge.ensolvers.com/login"
user = password = "user"

service = Service()
options = webdriver.ChromeOptions()
options.add_experimental_option("detach", True)

driver = webdriver.Chrome(service=service, options=options)
driver.get("https://qa-challenge.ensolvers.com")

driver.find_element(By.ID, "username").send_keys(user)
driver.find_element(By.ID, "password").send_keys(user)
driver.find_element(By.CLASS_NAME, "btn-primary").click()
