from teachable_machine import TeachableMachine

model = TeachableMachine(
    model_path="AI_Model/keras_model.h5",
    labels_file_path="AI_Model/labels.txt"
)

print("================================")
print("E-WASTE AI MODEL LOADED!")
print("================================")
