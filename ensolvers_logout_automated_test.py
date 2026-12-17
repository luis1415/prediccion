from ensolvers_login_automated_test import driver
from selenium.webdriver.common.by import By
import time

time.sleep(3)
driver.find_element(By.XPATH, "//*[@id='account-menu']/a").click()

time.sleep(3)
driver.find_element(By.XPATH, '//*[@id="account-menu"]/div/a[2]').click()
