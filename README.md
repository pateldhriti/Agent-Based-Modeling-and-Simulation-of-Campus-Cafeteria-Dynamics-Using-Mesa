# Agent-Based Modeling and Simulation of Campus Cafeteria Dynamics Using Mesa

This project is an **Agent-Based Model (ABM)** that simulates the dynamics of a campus cafeteria. It is built using the **[Mesa](https://mesa.readthedocs.io/en/stable/)** framework for Python and features a completely custom, real-time dashboard powered by **Tornado WebSockets** and **Chart.js**.

## Overview

The simulation models the interaction of three primary agent types in a dynamic environment:
- **Students (Blue)**: Arrive, join the food queue, search for clean tables with enough capacity for their group, eat, and leave.
- **Tables (Brown/Orange/Red)**: Have a specific capacity. They transition through states: Clean $\rightarrow$ Occupied $\rightarrow$ Dirty.
- **Staff (Green)**: Prioritize finding the nearest dirty table, move toward it, and clean it.

## Key Features

- **Custom Real-Time Dashboard**: Completely replaces the default Mesa visualization with a modern, dark-themed UI.
- **True Live Parameter Tuning**:
  - ⚡ **Live Params**: Change **Group Arrival Probability**, **Food Service Speed**, or **Cleaning Speed** on the fly. The server injects these changes instantly without resetting the simulation or reloading the page!
  - 🔄 **Structural Params**: Changing agent counts (Students, Tables, Table Capacity, Staff) triggers a silent, automatic model rebuild in the background.
- **Metrics Over Time**: Live Chart.js graph tracking the number of students in the queue, occupied tables, and dirty tables.

## Installation

1. Clone this repository:
   ```bash
   git clone https://github.com/pateldhriti/Agent-Based-Modeling-and-Simulation-of-Campus-Cafeteria-Dynamics-Using-Mesa.git
   cd Agent-Based-Modeling-and-Simulation-of-Campus-Cafeteria-Dynamics-Using-Mesa
   ```

2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. Install requirements (assuming Mesa and Tornado are needed):
   ```bash
   pip install mesa tornado pandas
   ```

## Running the Simulation

Simply run the entry point script:

```bash
python run.py
```

Then, open your web browser and navigate to:
**[http://127.0.0.1:8522](http://127.0.0.1:8522)**

## File Structure

- `model.py`: Defines the `CafeteriaModel` and tracks the simulation space, schedule, and data collection.
- `agent.py`: Defines the behaviors and state transitions of `StudentAgent`, `TableAgent`, and `StaffAgent`.
- `server.py`: The custom Tornado WebSocket server that handles real-time bidirectional communication and background simulation execution.
- `index.html`: The HTML/CSS/JS frontend providing the interactive UI, canvas rendering, and charts.
- `run.py`: The launcher script.

## Live Configuration Architecture

Instead of utilizing the standard `UserSettableParameter` logic from `mesa.visualization`, the app maintains a `live_config` dictionary that is mutated in real-time via WebSocket JSON messages. Agents read from this dictionary during their `step()` methods, allowing seamless adaptation to parameter shifts exactly at the tick they are changed.
