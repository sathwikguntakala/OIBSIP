# Oasis Infobyte Python Internship

Five Python projects I built for the Oasis Infobyte internship (OIBSIP), Python Programming track. Each folder has its own README with setup steps and more screenshots.

| | Project | What it does | Main tools |
|---|---|---|---|
| 1 | [Voice Assistant](Python-Task1-VoiceAssistant) | Understands spoken or typed requests: time, web search, reminders, weather and email | SpeechRecognition, pyttsx3 |
| 2 | [BMI Calculator](Python-Task2-BMICalculator) | Calculates BMI for several users and draws each person's trend | tkinter, SQLite, matplotlib |
| 3 | [Password Generator](Python-Task3-PasswordGenerator) | Makes strong random passwords and rates their strength | tkinter, `secrets` |
| 4 | [Weather App](Python-Task4-WeatherApp) | Shows current weather and a 5-day forecast for any city | tkinter, OpenWeatherMap |
| 5 | [Chat Application](Python-Task5-ChatApplication) | Real-time chat with accounts, rooms and saved history | sockets, threads, SQLite |

## Screenshots

| Voice Assistant | BMI Calculator |
|---|---|
| ![Text session with the voice assistant](Python-Task1-VoiceAssistant/screenshots/text_mode.png) | ![BMI result with a trend graph](Python-Task2-BMICalculator/screenshots/result.png) |

| Password Generator | Weather App |
|---|---|
| ![Password scored as strong](Python-Task3-PasswordGenerator/screenshots/strong.png) | ![Current weather and forecast, using sample values](Python-Task4-WeatherApp/screenshots/sample_results.png) |

| Chat Application |
|---|
| ![Two users talking in a chat room](Python-Task5-ChatApplication/screenshots/chat.png) |

The weather values in the picture are sample data.

## Run a project

You need Python 3.8 or newer.

```bash
git clone https://github.com/sathwikguntakala/OIBSIP.git
cd OIBSIP/Python-Task3-PasswordGenerator
pip install -r requirements.txt
python password_generator.py
```

Change the folder and file name for the other projects:

| Project | Start with |
|---|---|
| Voice Assistant | `python assistant.py --text` (leave out `--text` to use a microphone) |
| BMI Calculator | `python bmi_calculator.py` |
| Password Generator | `python password_generator.py` |
| Weather App | `python weather_app.py` (needs a free OpenWeatherMap key) |
| Chat Application | `python server.py`, then `python client.py` in a second terminal |

## Tests

Four of the projects have automatic tests, 73 in total. Run them from inside a project folder:

```bash
python -m unittest -v
```

## Author

Made by **Sathwik Guntakala**. [GitHub](https://github.com/sathwikguntakala) · [LinkedIn](https://www.linkedin.com/in/sathwik-guntakala-226213411) · [Portfolio](https://sathwik-guntakala.netlify.app/)
