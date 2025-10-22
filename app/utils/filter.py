from api.observation import observations_db
from api.monitoring import monitored_labs

# TODO
def filter_labs(time: int):
  pass

# TODO
def get_effective_date(obs):
  if "effectiveDateTime" in obs:
    return obs["effectiveDateTime"]
  elif "effectivePeriod" in obs:
    return obs["effectivePeriod"].get("start")
  return None