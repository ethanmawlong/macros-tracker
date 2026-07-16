from dataclasses import dataclass
from datetime import date
from typing import List

@dataclass
class Food:
    name: str
    protein: float
    carbs: float
    fats: float
    calories: float

@dataclass
class LogEntry:
    food: Food
    weight_g: float

    @property
    def computed_protein(self) -> float:
        return round((self.food.protein / 100) * self.weight_g, 1)
    
    @property
    def computed_carbs(self) -> float:
            return round((self.food.carbs / 100) * self.weight_g, 1)
    
    @property
    def computed_fats(self) -> float:
            return round((self.food.fats / 100) * self.weight_g, 1)
    
    @property
    def computed_calories(self) -> float:
            return round((self.food.calories / 100) * self.weight_g, 1)
    
@dataclass
class DailyTracker:
      day: date
      target_protein: float
      target_carbs: float
      target_fats: float
      target_calories: float
      entries: List[LogEntry]

      def get_totals(self):
            total_p = sum(entry.computed_protein for entry in self.entries)
            total_c = sum(entry.computed_carbs for entry in self.entries)
            total_f = sum(entry.computed_fats for entry in self.entries)
            total_cal = sum(entry.computed_calories for entry in self.entries)

            return {
                  "Protien": round(total_p, 1),
                  "Carbs": round(total_c, 1),
                  "Fats": round(total_f, 1),
                  "Calories": round(total_cal, 1),
            }
      
      def get_remaining(self):
            totals = self.get_totals()
            return {
                  "Protien": round(self.target_protein - totals["Protien"], 1),
                  "Carbs": round(self.target_carbs - totals["Carbs"], 1),
                  "Fats": round(self.target_fats - totals["Fats"], 1),
                  "Calories": round(self.target_calories - totals["Calories"], 1)
            }
      


chicken_breast = Food(name="Chicken Breast", protein=31.0, carbs=0.0, fats=3.6, calories=165.0)
white_rice = Food(name="White Rice", protein=2.7, carbs=28.0, fats=0.3, calories=130.0)
avocado = Food(name="Avocado", protein=2.0, carbs=8.5, fats=14.7, calories=160.0)

today = DailyTracker(
      day = date.today(),
      target_protein=180.0,
      target_carbs=200.0,
      target_fats=70.0,
      target_calories=2150.0,
      entries=[]
)

today.entries.append(LogEntry(food=chicken_breast,weight_g=200))
today.entries.append(LogEntry(food=white_rice, weight_g=150))

print("--- TODAY'S TOTAL CONSUMPTION ---")
print(today.get_totals())

print("\n--- REMAINING MACROS ---")
print(today.get_remaining())