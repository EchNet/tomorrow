# tasks/driver.py
from celery_app import celery
from circuit_io import CircuitEmitter
import time, random


@celery.task
def run_driver(circuit_id: str):
  """Simulate fetching or generating data for the given circuit."""
  emitter = CircuitEmitter(circuit_id)

  adjectives = ["Amazing", "Weird", "Mysterious", "Fun", "Challenging", "Delightful"]
  nouns = ["Canyon", "Festival", "Bakery", "Beach", "Trail", "Robot Zoo"]

  try:
    for i in range(random.randint(5, 12)):
      record = {
          "title":
          f"{random.choice(adjectives)} {random.choice(nouns)} #{i + 1}",
          "description": (f"Explore the wonders of {random.choice(adjectives)} "
                          f"{random.choice(nouns)} (activity {i + 1})."),
      }
      emitter.emit(record)
      time.sleep(random.uniform(0.3, 1.5))
  finally:
    emitter.close()
