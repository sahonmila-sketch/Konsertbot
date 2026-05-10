Write-Host "Python 3.12 o'rnatilmoqda... Iltimos kuting (bu 2-3 daqiqa vaqt olishi mumkin)!"
Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe" -OutFile "python-installer.exe"
Start-Process -FilePath ".\python-installer.exe" -ArgumentList "/quiet InstallAllUsers=0 PrependPath=1 Include_test=0" -Wait
Write-Host "Python muvaffaqiyatli o'rnatildi! Endi kutubxonalar o'rnatilmoqda..."
py -3.12 -m pip install -r requirements.txt
Write-Host "Kutubxonalar ham o'rnatildi! Endi botingiz butkul tayyor!"
Write-Host "Ishga tushirish uchun quyidagi komandani yozing: py -3.12 bot.py"
