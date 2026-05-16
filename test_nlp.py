from services.nlp.processor import process_text

# 🔥 TEST TEXT (realistic job description)
text = """
We are looking for a Machine Learning Intern with strong knowledge of Python,
TensorFlow, and Data Science concepts. Experience with NLP and Deep Learning is a plus.
"""

# Run NLP
result = process_text(text)

print("\n===== NLP TEST RESULT =====")
print("Cleaned:", result["cleaned_description"])
print("Skills:", result["skills"])
print("Summary:", result["summary"])
print("Category:", result["category"])