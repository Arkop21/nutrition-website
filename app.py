from flask import Flask, render_template, request
import requests
import os
import json

app = Flask(__name__)

# ---------------- CALCULATION ----------------

def calculate(age, weight_kg, cm_height, gender, activity, goal):

    m_height = cm_height / 100
    BMI = weight_kg / (m_height ** 2)

    if BMI < 18.5:
        status = "Underweight"
    elif BMI < 25:
        status = "Normal"
    else:
        status = "Overweight"

    if gender == "Male":
        BMR = 10 * weight_kg + 6.25 * cm_height - 5 * age + 5
    else:
        BMR = 10 * weight_kg + 6.25 * cm_height - 5 * age - 161

    if activity == "Lazy":
        factor = 1.2
    elif activity == "Normal":
        factor = 1.375
    else:
        factor = 1.9

    TDEE = BMR * factor

    if goal == "weight_loss":
        Cal = TDEE - 500
        Prot = weight_kg * 2
    elif goal == "weight_gain":
        Cal = TDEE + 300
        Prot = weight_kg * 1.8
    else:
        Cal = TDEE
        Prot = weight_kg * 1.4

    Fat = (Cal * 0.25) / 9
    Carbs = (Cal - (Prot * 4 + (Cal * 0.25))) / 4

    return BMI, status, Cal, Prot, Fat, Carbs


# ---------------- AI FUNCTION ----------------

# ---------------- AI FUNCTION ----------------

def generate_ai_plan(BMI, goal, Cal, Prot, Fat, Carbs):

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        print("GROQ ERROR: GROQ_API_KEY is missing")
        return "❌ Set GROQ_API_KEY first"

    url = "https://api.groq.com/openai/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {
                "role": "user",
                "content": f"""
Create a simple Pakistani diet plan.

BMI: {BMI:.1f}
Goal: {goal}
Calories: {Cal:.0f}
Protein: {Prot:.1f}g
Fat: {Fat:.1f}g
Carbs: {Carbs:.1f}g

Keep it short, practical, and structured (breakfast, lunch, dinner).
"""
            }
        ]
    }

    try:
        response = requests.post(url, headers=headers, json=data, timeout=20)

        if response.status_code != 200:
            print("GROQ API ERROR:", response.status_code, response.text)
            return f"❌ AI ERROR: {response.text}"

        result = response.json()
        return result["choices"][0]["message"]["content"]

    except Exception as e:
        print("GROQ EXCEPTION:", str(e))
        return f"❌ ERROR: {str(e)}"



# ---------------- ROUTE ----------------

@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        age = int(request.form["age"])
        weight = float(request.form["weight"])
        height = float(request.form["height"])

        weight_unit = request.form["weight_unit"]
        height_unit = request.form["height_unit"]

        gender = request.form["gender"]
        activity = request.form["activity"]
        goal = request.form["goal"]

        if weight_unit == "pounds":
            weight = weight / 2.20462

        if height_unit == "feet":
            height = height * 30.48
        elif height_unit == "m":
            height = height * 100

        BMI, status, Cal, Prot, Fat, Carbs = calculate(
            age, weight, height, gender, activity, goal
        )

        ai_plan = generate_ai_plan(BMI, goal, Cal, Prot, Fat, Carbs)

        chart_data = json.dumps({
            "protein": Prot,
            "fat": Fat,
            "carbs": Carbs
        })

        return render_template("index.html",
                               BMI=round(BMI,2),
                               status=status,
                               calories=round(Cal,0),
                               protein=round(Prot,1),
                               fat=round(Fat,1),
                               carbs=round(Carbs,1),
                               ai_plan=ai_plan,
                               chart_data=chart_data)

    return render_template("index.html")


# ---------------- RUN ----------------

if __name__ == "__main__":
    app.run(debug=True)
