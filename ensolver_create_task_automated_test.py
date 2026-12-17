from ensolvers_login_automated_test import driver
from selenium.webdriver.common.by import By
import time

time.sleep(3)
driver.find_elements(By.CLASS_NAME, "mr-2")[0].click()

time.sleep(3)
driver.find_element(By.CLASS_NAME, "jh-create-entity").click()

time.sleep(3)
driver.find_element(By.ID, "to-do-item-title").send_keys("test")

driver.find_element(By.ID, "to-do-item-description").send_keys("test")
driver.find_element(By.ID, "save-entity").click()
