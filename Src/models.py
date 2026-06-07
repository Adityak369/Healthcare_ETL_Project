class Patient:
    def __init__(self, patient_id, name, dob, gender):
        self.patient_id = patient_id
        self.name = name
        self.dob = dob
        self.gender = gender


class Appointment:
    def __init__(self, appointment_id, patient_id, start_time, end_time, doctor_id):
        self.appointment_id = appointment_id
        self.patient_id = patient_id
        self.start_time = start_time
        self.end_time = end_time
        self.doctor_id = doctor_id