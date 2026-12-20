def get_avg_gpa(student_grades):
    total_gpa = 0
    for v in student_grades.values():
        total_gpa_points = 0

        for i in v:
            if i>=85:
                total_gpa_points += 4.0
            elif i>=80:
                total_gpa_points += 3.7
            elif i>=70:
                total_gpa_points += 3.0
            elif i>=50:
                total_gpa_points += 1.9
            else:
                total_gpa_points += 0.0
            
        gpa = total_gpa_points / len(v)

        total_gpa += gpa
    
    return total_gpa / len(student_grades)

print(get_avg_gpa({"0123": [75,66,91], "9876":[99,98,95,100]}))