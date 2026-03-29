import tkinter as tk
from tkinter import messagebox
from model import predict_disease_risk


def run_diagnosis():

    result = predict_disease_risk(
        fever.get(),
        cough.get(),
        fatigue.get(),
        headache.get(),
        nausea.get(),
        vomiting.get(),
        diarrhea.get(),
        sore_throat.get(),
        chest_pain.get(),
        chills.get(),
        body_pain.get(),
        loss_of_appetite.get()
    )

    output = f"""
Disease: {result['disease']}

Confidence: {result['confidence']} %

Risk Level: {result['risk_level']}

Treatment:
{result['treatment']}

Medication:
{result['medication']}
"""

    messagebox.showinfo("AI Diagnosis Report", output)


# Main window
window = tk.Tk()
window.title("AI Clinical Decision Support System")
window.geometry("500x600")

title = tk.Label(window, text="AI Clinical Diagnosis System", font=("Arial",16))
title.pack(pady=10)


# Symptoms
fever = tk.IntVar()
cough = tk.IntVar()
fatigue = tk.IntVar()
headache = tk.IntVar()
nausea = tk.IntVar()
vomiting = tk.IntVar()
diarrhea = tk.IntVar()
sore_throat = tk.IntVar()
chest_pain = tk.IntVar()
chills = tk.IntVar()
body_pain = tk.IntVar()
loss_of_appetite = tk.IntVar()


tk.Checkbutton(window,text="Fever",variable=fever).pack()
tk.Checkbutton(window,text="Cough",variable=cough).pack()
tk.Checkbutton(window,text="Fatigue",variable=fatigue).pack()
tk.Checkbutton(window,text="Headache",variable=headache).pack()
tk.Checkbutton(window,text="Nausea",variable=nausea).pack()
tk.Checkbutton(window,text="Vomiting",variable=vomiting).pack()
tk.Checkbutton(window,text="Diarrhea",variable=diarrhea).pack()
tk.Checkbutton(window,text="Sore Throat",variable=sore_throat).pack()
tk.Checkbutton(window,text="Chest Pain",variable=chest_pain).pack()
tk.Checkbutton(window,text="Chills",variable=chills).pack()
tk.Checkbutton(window,text="Body Pain",variable=body_pain).pack()
tk.Checkbutton(window,text="Loss of Appetite",variable=loss_of_appetite).pack()


diagnose_button = tk.Button(
    window,
    text="Run AI Diagnosis",
    command=run_diagnosis,
    bg="green",
    fg="white",
    font=("Arial",12)
)

diagnose_button.pack(pady=20)


window.mainloop()