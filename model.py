from mesa import Model
from mesa.space import MultiGrid
from mesa.time import RandomActivation
from mesa.datacollection import DataCollector

from agent import StudentAgent, TableAgent, StaffAgent

# Live-updatable parameters — changes here take effect on the NEXT step
# without requiring a full simulation reset.
live_config = {
    "cleaning_speed": 0.3,
    "food_service_speed": 1,
    "group_probability": 0.3,
}


class CafeteriaModel(Model):

    def __init__(
        self,
        width=15,
        height=15,
        num_students=30,
        num_tables=10,
        table_capacity=4,
        staff_count=1,
        group_probability=0.3,
        food_service_speed=1,
        cleaning_speed=0.3
    ):

        super().__init__()

        self.grid = MultiGrid(width, height, True)
        self.schedule = RandomActivation(self)

        self.running = True

        # Sync live_config with the values used to initialise this model
        live_config["cleaning_speed"] = cleaning_speed
        live_config["food_service_speed"] = food_service_speed
        live_config["group_probability"] = group_probability

        # Track structural params so the server knows when a real reset is needed
        self._structural_params = {
            "num_students": num_students,
            "num_tables": num_tables,
            "table_capacity": table_capacity,
            "staff_count": staff_count,
        }

        self.food_queue = []

        self.datacollector = DataCollector(
            {
                "Food Queue": lambda m: len(m.food_queue),
                "Occupied Tables": lambda m: sum(
                    1 for a in m.schedule.agents
                    if isinstance(a, TableAgent) and a.status == "occupied"
                ),
                "Dirty Tables": lambda m: sum(
                    1 for a in m.schedule.agents
                    if isinstance(a, TableAgent) and a.status == "dirty"
                )
            }
        )

        # students
        for i in range(num_students):

            student = StudentAgent(i, self)
            self.schedule.add(student)

            x = self.random.randrange(self.grid.width)
            y = self.random.randrange(self.grid.height)

            self.grid.place_agent(student, (x, y))

        # tables
        for i in range(num_tables):

            table = TableAgent(100 + i, self, table_capacity)
            self.schedule.add(table)

            x = self.random.randrange(self.grid.width)
            y = self.random.randrange(self.grid.height)

            self.grid.place_agent(table, (x, y))

        # staff
        for i in range(staff_count):

            staff = StaffAgent(500 + i, self)
            self.schedule.add(staff)

            x = self.random.randrange(self.grid.width)
            y = self.random.randrange(self.grid.height)

            self.grid.place_agent(staff, (x, y))

        # collect initial data
        self.datacollector.collect(self)

    # ------------------------------------------------------------------ #
    # Properties that read from live_config — update instantly via slider #
    # ------------------------------------------------------------------ #

    @property
    def cleaning_speed(self):
        return live_config["cleaning_speed"]

    @property
    def food_service_speed(self):
        return live_config["food_service_speed"]

    @property
    def group_probability(self):
        return live_config["group_probability"]

    # ------------------------------------------------------------------ #

    def process_food_queue(self):

        for _ in range(self.food_service_speed):

            if len(self.food_queue) > 0:

                student = self.food_queue.pop(0)
                student.state = "searching_table"

    def step(self):

        self.process_food_queue()

        self.schedule.step()

        self.datacollector.collect(self)