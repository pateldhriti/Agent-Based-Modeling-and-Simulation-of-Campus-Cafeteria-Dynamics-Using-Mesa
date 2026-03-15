from mesa import Agent


class StudentAgent(Agent):

    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)

        self.state = "arriving"

        if self.random.random() < model.group_probability:
            self.group_size = self.random.randint(2, 4)
        else:
            self.group_size = 1

        self.wait_time = 0
        self.eating_time = 0
        self.current_table = None

    def move(self):

        possible_steps = self.model.grid.get_neighborhood(
            self.pos,
            moore=True,
            include_center=False
        )

        new_position = self.random.choice(possible_steps)
        self.model.grid.move_agent(self, new_position)

    def join_food_queue(self):

        self.model.food_queue.append(self)
        self.state = "waiting_food"

    def search_table(self):

        cellmates = self.model.grid.get_cell_list_contents([self.pos])

        for agent in cellmates:

            if isinstance(agent, TableAgent):

                if agent.status == "clean":

                    if agent.capacity - agent.occupied >= self.group_size:

                        agent.occupied += self.group_size
                        agent.status = "occupied"

                        self.current_table = agent
                        self.eating_time = self.random.randint(8, 15)

                        self.state = "eating"
                        return

    def eat(self):

        self.eating_time -= 1

        if self.eating_time <= 0:

            table = self.current_table

            table.occupied -= self.group_size

            if table.occupied <= 0:
                table.status = "dirty"

            self.current_table = None
            self.state = "leaving"

    def step(self):

        if self.state == "arriving":

            self.move()

            if self.random.random() < 0.2:
                self.join_food_queue()

        elif self.state == "waiting_food":
            pass

        elif self.state == "searching_table":

            self.move()
            self.search_table()

        elif self.state == "eating":
            self.eat()

        elif self.state == "leaving":
            self.move()


class TableAgent(Agent):

    def __init__(self, unique_id, model, capacity):

        super().__init__(unique_id, model)

        self.capacity = capacity
        self.occupied = 0
        self.status = "clean"

    def step(self):
        pass


class StaffAgent(Agent):

    def __init__(self, unique_id, model):

        super().__init__(unique_id, model)
        self.target_table = None  # the dirty table this staff member is heading toward

    def find_dirty_table(self):
        """Find the nearest dirty table and set it as the target."""
        closest = None
        closest_dist = float("inf")

        for agent in self.model.schedule.agents:
            if isinstance(agent, TableAgent) and agent.status == "dirty":
                dx = abs(agent.pos[0] - self.pos[0])
                dy = abs(agent.pos[1] - self.pos[1])
                dist = dx + dy
                if dist < closest_dist:
                    closest_dist = dist
                    closest = agent

        self.target_table = closest

    def move_toward(self, target_pos):
        """Move one step closer to target_pos using the available neighborhood."""
        tx, ty = target_pos
        best = None
        best_dist = float("inf")

        for cell in self.model.grid.get_neighborhood(self.pos, moore=True, include_center=False):
            dx = abs(cell[0] - tx)
            dy = abs(cell[1] - ty)
            dist = dx + dy
            if dist < best_dist:
                best_dist = dist
                best = cell

        if best:
            self.model.grid.move_agent(self, best)

    def move(self):
        possible_steps = self.model.grid.get_neighborhood(
            self.pos,
            moore=True,
            include_center=False
        )
        new_position = self.random.choice(possible_steps)
        self.model.grid.move_agent(self, new_position)

    def clean_tables(self):
        """Clean a dirty table if the staff is standing on its cell."""
        cellmates = self.model.grid.get_cell_list_contents([self.pos])
        for agent in cellmates:
            if isinstance(agent, TableAgent) and agent.status == "dirty":
                if self.random.random() <= self.model.cleaning_speed:
                    agent.status = "clean"
                    agent.occupied = 0
                    self.target_table = None
                return

    def step(self):

        # Clear target if it's no longer dirty
        if self.target_table is not None and self.target_table.status != "dirty":
            self.target_table = None

        # Find a dirty table if we don't have a target
        if self.target_table is None:
            self.find_dirty_table()

        if self.target_table is not None:
            # Navigate toward the dirty table and try to clean on arrival
            self.move_toward(self.target_table.pos)
            self.clean_tables()
        else:
            # No dirty tables — wander randomly
            self.move()