#!/usr/bin/env python3
# ===============================
# Q-LEARNING TRAINING (IGNITION)
# ROS 2
# ===============================

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

import numpy as np
from itertools import product
from std_srvs.srv import Empty

from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan

# -------------------------------
# PARAMETERS
# -------------------------------
MAX_EPISODES = 200
MAX_STEPS = 300

ALPHA = 0.5
GAMMA = 0.9

T_INIT = 25.0
T_MIN = 0.01
T_GRAD = 0.95

MAX_LIDAR_DIST = 2.0
COLLISION_DIST = 0.25

# -------------------------------
# Q-LEARNING
# -------------------------------
class QLearning:
    def __init__(self):
        self.actions = [0, 1, 2]  # forward, left, right
        self.state_space = np.array(list(product([0,1,2],[0,1,2])))
        self.Q = np.zeros((len(self.state_space), len(self.actions)))

    def get_state(self, scan):
        left = min(scan[:30])
        right = min(scan[-30:])

        s1 = 0 if left < 0.6 else 1 if left < 1.2 else 2
        s2 = 0 if right < 0.6 else 1 if right < 1.2 else 2
        return np.where((self.state_space == [s1, s2]).all(axis=1))[0][0]

    def softmax(self, s, T):
        q = self.Q[s]
        p = np.exp(q / T) / np.sum(np.exp(q / T))
        return np.random.choice(len(q), p=p)

    def update(self, s, a, r, s2):
        self.Q[s,a] += ALPHA * (r + GAMMA * np.max(self.Q[s2]) - self.Q[s,a])

# -------------------------------
# NODE
# -------------------------------
class TrainNode(Node):
    def __init__(self):
        super().__init__('qlearning_train_ign')

        self.scan = None
        self.create_subscription(LaserScan, '/scan', self.scan_cb,
                                 qos_profile_sensor_data)

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.reset_cli = self.create_client(Empty, '/world/default/reset')

        self.ql = QLearning()
        self.T = T_INIT

        self.episode = 1
        self.step = 0
        self.timer = self.create_timer(0.2, self.loop)

    def scan_cb(self, msg):
        scan = np.array(msg.ranges)
        scan = scan[np.isfinite(scan)]
        self.scan = np.clip(scan, 0.05, MAX_LIDAR_DIST)

    def loop(self):
        if self.scan is None:
            return

        s = self.ql.get_state(self.scan)
        crash = min(self.scan) < COLLISION_DIST

        a = self.ql.softmax(s, self.T)
        self.publish_action(a)

        reward = -100 if crash else 1
        s2 = self.ql.get_state(self.scan)
        self.ql.update(s, a, reward, s2)

        self.step += 1

        if crash or self.step >= MAX_STEPS:
            self.get_logger().info(f"Episode {self.episode} finished")
            self.reset_world()
            self.step = 0
            self.episode += 1
            self.T = max(T_MIN, self.T * T_GRAD)

            if self.episode > MAX_EPISODES:
                np.save("Qtable.npy", self.ql.Q)
                self.get_logger().info("Training completed, Q-table saved")
                rclpy.shutdown()

    def publish_action(self, a):
        msg = Twist()
        if a == 0:
            msg.linear.x = 0.2
        elif a == 1:
            msg.angular.z = 0.6
        else:
            msg.angular.z = -0.6
        self.cmd_pub.publish(msg)

    def reset_world(self):
        if self.reset_cli.wait_for_service(1.0):
            self.reset_cli.call_async(Empty.Request())

# -------------------------------
def main():
    rclpy.init()
    node = TrainNode()
    rclpy.spin(node)

if __name__ == '__main__':
    main()

############################################################################
#robot real entrenado con ign
#!/usr/bin/env python3
# ===============================
# Q-LEARNING REAL ROBOT (TEST)
# ROS 2
# ===============================

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

import numpy as np
from itertools import product

from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan

# -------------------------------
# SAFETY PARAMETERS
# -------------------------------
MAX_LIDAR_DIST = 2.0
HARD_STOP_DIST = 0.30
MAX_LINEAR_SPEED = 0.15
MAX_ANGULAR_SPEED = 0.4

# -------------------------------
# Q-LEARNING (TEST ONLY)
# -------------------------------
class QPolicy:
    def __init__(self):
        self.actions = [0, 1, 2]
        self.state_space = np.array(list(product([0,1,2],[0,1,2])))
        self.Q = np.load("Qtable.npy")

    def get_state(self, scan):
        left = min(scan[:30])
        right = min(scan[-30:])
        s1 = 0 if left < 0.6 else 1 if left < 1.2 else 2
        s2 = 0 if right < 0.6 else 1 if right < 1.2 else 2
        return np.where((self.state_space == [s1, s2]).all(axis=1))[0][0]

    def best_action(self, s):
        return np.argmax(self.Q[s])

# -------------------------------
# NODE
# -------------------------------
class RealRobotNode(Node):
    def __init__(self):
        super().__init__('qlearning_real_robot')

        self.scan = None
        self.create_subscription(LaserScan, '/scan', self.scan_cb,
                                 qos_profile_sensor_data)

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.policy = QPolicy()

        self.timer = self.create_timer(0.2, self.loop)

    def scan_cb(self, msg):
        scan = np.array(msg.ranges)
        scan = scan[np.isfinite(scan)]
        self.scan = np.clip(scan, 0.05, MAX_LIDAR_DIST)

    def loop(self):
        if self.scan is None:
            return

        # HARD SAFETY STOP
        if min(self.scan) < HARD_STOP_DIST:
            self.stop()
            self.get_logger().warn("HARD STOP!")
            return

        s = self.policy.get_state(self.scan)
        a = self.policy.best_action(s)
        self.publish_action(a)

    def publish_action(self, a):
        msg = Twist()
        if a == 0:
            msg.linear.x = MAX_LINEAR_SPEED
        elif a == 1:
            msg.angular.z = MAX_ANGULAR_SPEED
        else:
            msg.angular.z = -MAX_ANGULAR_SPEED
        self.cmd_pub.publish(msg)

    def stop(self):
        self.cmd_pub.publish(Twist())

# -------------------------------
def main():
    rclpy.init()
    node = RealRobotNode()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
#Entrenamiento clasico
#!/usr/bin/env python3
# =====================================
# Q-LEARNING TRAINING
# Gazebo Classic + ROS 2
# =====================================

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

import numpy as np
from itertools import product
from std_srvs.srv import Empty

from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan

# -----------------------
# PARAMETERS
# -----------------------
MAX_EPISODES = 200
MAX_STEPS = 300

ALPHA = 0.5
GAMMA = 0.9

T_INIT = 20.0
T_MIN = 0.05
T_GRAD = 0.95

MAX_LIDAR_DIST = 2.5
COLLISION_DIST = 0.25

LINEAR_SPEED = 0.22
ANGULAR_SPEED = 0.7

# -----------------------
# Q-LEARNING
# -----------------------
class QLearning:
    def __init__(self):
        self.actions = [0, 1, 2]  # forward, left, right
        self.state_space = np.array(list(product([0,1,2],[0,1,2])))
        self.Q = np.zeros((len(self.state_space), len(self.actions)))

    def get_state(self, scan):
        left = min(scan[:30])
        right = min(scan[-30:])

        s1 = 0 if left < 0.6 else 1 if left < 1.2 else 2
        s2 = 0 if right < 0.6 else 1 if right < 1.2 else 2

        return np.where((self.state_space == [s1, s2]).all(axis=1))[0][0]

    def softmax(self, s, T):
        q = self.Q[s]
        probs = np.exp(q / T) / np.sum(np.exp(q / T))
        return np.random.choice(len(q), p=probs)

    def update(self, s, a, r, s2):
        self.Q[s,a] += ALPHA * (r + GAMMA * np.max(self.Q[s2]) - self.Q[s,a])

# -----------------------
# NODE
# -----------------------
class TrainNode(Node):
    def __init__(self):
        super().__init__('qlearning_train_gazebo')

        self.scan = None
        self.create_subscription(
            LaserScan, '/scan', self.scan_cb, qos_profile_sensor_data
        )

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.reset_cli = self.create_client(Empty, '/reset_world')

        self.ql = QLearning()
        self.T = T_INIT

        self.episode = 1
        self.step = 0

        self.timer = self.create_timer(0.2, self.loop)
        self.get_logger().info("Q-learning training started (Gazebo Classic)")

    def scan_cb(self, msg):
        scan = np.array(msg.ranges)
        scan = scan[np.isfinite(scan)]
        self.scan = np.clip(scan, 0.05, MAX_LIDAR_DIST)

    def loop(self):
        if self.scan is None:
            return

        s = self.ql.get_state(self.scan)
        crash = min(self.scan) < COLLISION_DIST

        a = self.ql.softmax(s, self.T)
        self.send_action(a)

        #reward = -100 if crash else 1
        if crash:
            reward = -100
        else:
            reward = 0.5  # base
        if a == 0:  # moverse hacia adelante
            reward += 1.0
        else:       # girar
            reward += 0.1
        s2 = self.ql.get_state(self.scan)
        self.ql.update(s, a, reward, s2)

        self.step += 1

        if crash or self.step >= MAX_STEPS:
            self.get_logger().info(
                f"Episode {self.episode} finished | T={self.T:.2f}"
            )
            self.reset_world()
            self.step = 0
            self.episode += 1
            self.T = max(T_MIN, self.T * T_GRAD)

            if self.episode > MAX_EPISODES:
                np.save("Qtable.npy", self.ql.Q)
                self.get_logger().info("Training finished, Qtable saved")
                rclpy.shutdown()

    def send_action(self, a):
        msg = Twist()
        if a == 0:
            msg.linear.x = LINEAR_SPEED
        elif a == 1:
            msg.angular.z = ANGULAR_SPEED
        else:
            msg.angular.z = -ANGULAR_SPEED
        self.cmd_pub.publish(msg)

    def reset_world(self):
        if self.reset_cli.wait_for_service(1.0):
            self.reset_cli.call_async(Empty.Request())

# -----------------------
def main():
    rclpy.init()
    node = TrainNode()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
#########################################
#!/usr/bin/env python3
# =====================================
# Q-LEARNING EXECUTION
# REAL ROBOT – ROS 2
# =====================================

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

import numpy as np
from itertools import product

from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan

# -----------------------
# SAFETY LIMITS
# -----------------------
MAX_LIDAR_DIST = 2.5
HARD_STOP_DIST = 0.30

MAX_LINEAR_SPEED = 0.15
MAX_ANGULAR_SPEED = 0.4

# -----------------------
# POLICY
# -----------------------
class QPolicy:
    def __init__(self):
        self.actions = [0, 1, 2]
        self.state_space = np.array(list(product([0,1,2],[0,1,2])))
        self.Q = np.load("Qtable.npy")

    def get_state(self, scan):
        left = min(scan[:30])
        right = min(scan[-30:])

        s1 = 0 if left < 0.6 else 1 if left < 1.2 else 2
        s2 = 0 if right < 0.6 else 1 if right < 1.2 else 2

        return np.where((self.state_space == [s1, s2]).all(axis=1))[0][0]

    def best_action(self, s):
        return int(np.argmax(self.Q[s]))

# -----------------------
# NODE
# -----------------------
class RealRobotNode(Node):
    def __init__(self):
        super().__init__('qlearning_real_robot')

        self.scan = None
        self.create_subscription(
            LaserScan, '/scan', self.scan_cb, qos_profile_sensor_data
        )

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.policy = QPolicy()

        self.timer = self.create_timer(0.2, self.loop)
        self.get_logger().info("Q-learning real robot node started")

    def scan_cb(self, msg):
        scan = np.array(msg.ranges)
        scan = scan[np.isfinite(scan)]
        self.scan = np.clip(scan, 0.05, MAX_LIDAR_DIST)

    def loop(self):
        if self.scan is None:
            return

        # HARD SAFETY STOP
        if min(self.scan) < HARD_STOP_DIST:
            self.stop()
            self.get_logger().warn("EMERGENCY STOP")
            return

        s = self.policy.get_state(self.scan)
        a = self.policy.best_action(s)
        self.send_action(a)

    def send_action(self, a):
        msg = Twist()
        if a == 0:
            msg.linear.x = MAX_LINEAR_SPEED
        elif a == 1:
            msg.angular.z = MAX_ANGULAR_SPEED
        else:
            msg.angular.z = -MAX_ANGULAR_SPEED
        self.cmd_pub.publish(msg)

    def stop(self):
        self.cmd_pub.publish(Twist())

# -----------------------
def main():
    rclpy.init()
    node = RealRobotNode()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
#####################################DQN clasic
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

import numpy as np
import random
from collections import deque

import torch
import torch.nn as nn
import torch.optim as optim

from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_srvs.srv import Empty

# --------------------
# PARAMETERS
# --------------------
STATE_SIZE = 5
ACTION_SIZE = 3

MAX_EPISODES = 300
MAX_STEPS = 400

EPSILON = 1.0
EPSILON_MIN = 0.05
EPSILON_DECAY = 0.995

GAMMA = 0.99
LR = 1e-3
BATCH_SIZE = 64
MEMORY_SIZE = 50000

MAX_LIDAR_RANGE = 3.0
CRASH_DISTANCE = 0.25

LINEAR_SPEED = 0.22
ANGULAR_SPEED = 0.8

# --------------------
# DQN NETWORK
# --------------------
class DQN(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(STATE_SIZE, 64),
            nn.ReLU(),
            nn.Linear(64, 64),
            nn.ReLU(),
            nn.Linear(64, ACTION_SIZE)
        )

    def forward(self, x):
        return self.net(x)

# --------------------
# NODE
# --------------------
class DQNTrainer(Node):
    def __init__(self):
        super().__init__('dqn_train_node')

        self.scan = None
        self.create_subscription(
            LaserScan, '/scan', self.scan_cb, qos_profile_sensor_data
        )

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.reset_cli = self.create_client(Empty, '/reset_world')

        self.policy_net = DQN()
        self.target_net = DQN()
        self.target_net.load_state_dict(self.policy_net.state_dict())

        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=LR)
        self.memory = deque(maxlen=MEMORY_SIZE)

        self.epsilon = EPSILON
        self.episode = 1
        self.step = 0

        self.timer = self.create_timer(0.15, self.loop)
        self.get_logger().info("DQN training started (Gazebo Classic)")

    # --------------------
    def scan_cb(self, msg):
        self.scan = msg

    # --------------------
    def get_state(self):
        def sector(min_deg, max_deg):
            angles = np.linspace(self.scan.angle_min,
                                 self.scan.angle_max,
                                 len(self.scan.ranges))
            mask = (angles >= np.deg2rad(min_deg)) & (angles <= np.deg2rad(max_deg))
            data = np.array(self.scan.ranges)[mask]
            data = data[np.isfinite(data)]
            return min(data) if len(data) > 0 else MAX_LIDAR_RANGE

        state = np.array([
            sector(60, 120),
            sector(20, 60),
            sector(-20, 20),
            sector(-60, -20),
            sector(-120, -60)
        ])

        return np.clip(state / MAX_LIDAR_RANGE, 0.0, 1.0)

    # --------------------
    def select_action(self, state):
        if random.random() < self.epsilon:
            return random.randint(0, ACTION_SIZE - 1)
        with torch.no_grad():
            q = self.policy_net(torch.FloatTensor(state))
            return int(torch.argmax(q))

    # --------------------
    def send_action(self, a):
        msg = Twist()
        if a == 0:
            msg.linear.x = LINEAR_SPEED
        elif a == 1:
            msg.angular.z = ANGULAR_SPEED
        else:
            msg.angular.z = -ANGULAR_SPEED
        self.cmd_pub.publish(msg)

    # --------------------
    def train_step(self):
        if len(self.memory) < BATCH_SIZE:
            return

        batch = random.sample(self.memory, BATCH_SIZE)
        s, a, r, s2, d = zip(*batch)

        s = torch.FloatTensor(s)
        s2 = torch.FloatTensor(s2)
        a = torch.LongTensor(a).unsqueeze(1)
        r = torch.FloatTensor(r)
        d = torch.FloatTensor(d)

        q = self.policy_net(s).gather(1, a).squeeze()
        q_next = self.target_net(s2).max(1)[0]
        target = r + GAMMA * q_next * (1 - d)

        loss = nn.MSELoss()(q, target.detach())
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

    # --------------------
    def loop(self):
        if self.scan is None:
            return

        state = self.get_state()
        crash = np.min(state) * MAX_LIDAR_RANGE < CRASH_DISTANCE

        action = self.select_action(state)
        self.send_action(action)

        reward = -100.0 if crash else 1.0
        next_state = self.get_state()
        done = float(crash)

        self.memory.append((state, action, reward, next_state, done))
        self.train_step()

        self.step += 1

        if crash or self.step >= MAX_STEPS:
            self.reset_cli.call_async(Empty.Request())
            self.step = 0
            self.episode += 1
            self.epsilon = max(EPSILON_MIN, self.epsilon * EPSILON_DECAY)
            self.target_net.load_state_dict(self.policy_net.state_dict())

            self.get_logger().info(
                f"Episode {self.episode} | ε={self.epsilon:.2f}"
            )

            if self.episode > MAX_EPISODES:
                torch.save(self.policy_net.state_dict(), "dqn_model.pt")
                self.get_logger().info("Training finished")
                rclpy.shutdown()

# --------------------
def main():
    rclpy.init()
    node = DQNTrainer()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
##################DQN robot real
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

import numpy as np
import torch
import torch.nn as nn

from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan

STATE_SIZE = 5
ACTION_SIZE = 3

MAX_RANGE = 3.0
EMERGENCY_STOP = 0.30

MAX_LIN = 0.15
MAX_ANG = 0.4

class DQN(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(STATE_SIZE, 64),
            nn.ReLU(),
            nn.Linear(64, 64),
            nn.ReLU(),
            nn.Linear(64, ACTION_SIZE)
        )

    def forward(self, x):
        return self.net(x)

class RealDQN(Node):
    def __init__(self):
        super().__init__('dqn_real_robot')

        self.scan = None
        self.create_subscription(
            LaserScan, '/scan', self.scan_cb, qos_profile_sensor_data
        )

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)

        self.model = DQN()
        self.model.load_state_dict(torch.load("dqn_model.pt"))
        self.model.eval()

        self.timer = self.create_timer(0.2, self.loop)
        self.get_logger().info("DQN real robot node started")

    def scan_cb(self, msg):
        self.scan = msg

    def get_state(self):
        def sector(a, b):
            angles = np.linspace(self.scan.angle_min,
                                 self.scan.angle_max,
                                 len(self.scan.ranges))
            mask = (angles >= np.deg2rad(a)) & (angles <= np.deg2rad(b))
            data = np.array(self.scan.ranges)[mask]
            data = data[np.isfinite(data)]
            return min(data) if len(data) > 0 else MAX_RANGE

        state = np.array([
            sector(60, 120),
            sector(20, 60),
            sector(-20, 20),
            sector(-60, -20),
            sector(-120, -60)
        ])

        return np.clip(state / MAX_RANGE, 0.0, 1.0)

    def loop(self):
        if self.scan is None:
            return

        state = self.get_state()
        if np.min(state) * MAX_RANGE < EMERGENCY_STOP:
            self.cmd_pub.publish(Twist())
            self.get_logger().warn("EMERGENCY STOP")
            return

        with torch.no_grad():
            q = self.model(torch.FloatTensor(state))
            a = int(torch.argmax(q))

        msg = Twist()
        if a == 0:
            msg.linear.x = MAX_LIN
        elif a == 1:
            msg.angular.z = MAX_ANG
        else:
            msg.angular.z = -MAX_ANG

        self.cmd_pub.publish(msg)

def main():
    rclpy.init()
    node = RealDQN()
    rclpy.spin(node)

if __name__ == '__main__':
    main()
#####################con ign y robot blue
#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

import numpy as np
import random
from collections import deque

import torch
import torch.nn as nn
import torch.optim as optim

from geometry_msgs.msg import Twist
from sensor_msgs.msg import LaserScan
from std_srvs.srv import Empty

# -------------------------
# PARAMETERS
# -------------------------
STATE_SIZE = 5
ACTION_SIZE = 3

MAX_EPISODES = 250
MAX_STEPS = 400

EPSILON = 1.0
EPSILON_MIN = 0.05
EPSILON_DECAY = 0.995

GAMMA = 0.99
LR = 1e-3
BATCH = 64
MEMORY = 40000

MAX_RANGE = 3.5
CRASH_DIST = 0.25

LIN_SPEED = 0.22
ANG_SPEED = 0.8

WORLD_RESET_SERVICE = "/world/blue_world/reset"  # ⚠️ cambia si tu mundo se llama distinto

# -------------------------
# DQN
# -------------------------
class DQN(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(STATE_SIZE, 64),
            nn.ReLU(),
            nn.Linear(64, 64),
            nn.ReLU(),
            nn.Linear(64, ACTION_SIZE)
        )

    def forward(self, x):
        return self.net(x)

# -------------------------
# NODE
# -------------------------
class DQNBlueTrainer(Node):
    def __init__(self):
        super().__init__('dqn_blue_ign')

        self.scan = None
        self.create_subscription(
            LaserScan, '/scan', self.scan_cb, qos_profile_sensor_data
        )

        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.reset_cli = self.create_client(Empty, WORLD_RESET_SERVICE)

        self.policy = DQN()
        self.target = DQN()
        self.target.load_state_dict(self.policy.state_dict())

        self.optimizer = optim.Adam(self.policy.parameters(), lr=LR)
        self.memory = deque(maxlen=MEMORY)

        self.epsilon = EPSILON
        self.episode = 1
        self.step = 0

        self.timer = self.create_timer(0.15, self.loop)
        self.get_logger().info("🧠 DQN Blue + Ignition iniciado")

    def scan_cb(self, msg):
        self.scan = msg

    # -------------------------
    def get_state(self):
        def sector(a, b):
            angles = np.linspace(self.scan.angle_min,
                                 self.scan.angle_max,
                                 len(self.scan.ranges))
            mask = (angles >= np.deg2rad(a)) & (angles <= np.deg2rad(b))
            data = np.array(self.scan.ranges)[mask]
            data = data[np.isfinite(data)]
            return min(data) if len(data) else MAX_RANGE

        state = np.array([
            sector(60, 120),
            sector(20, 60),
            sector(-20, 20),
            sector(-60, -20),
            sector(-120, -60)
        ])

        return np.clip(state / MAX_RANGE, 0.0, 1.0)

    # -------------------------
    def select_action(self, s):
        if random.random() < self.epsilon:
            return random.randint(0, ACTION_SIZE - 1)
        with torch.no_grad():
            q = self.policy(torch.FloatTensor(s))
            return int(torch.argmax(q))

    # -------------------------
    def send_action(self, a):
        msg = Twist()
        if a == 0:
            msg.linear.x = LIN_SPEED
        elif a == 1:
            msg.angular.z = ANG_SPEED
        else:
            msg.angular.z = -ANG_SPEED
        self.cmd_pub.publish(msg)

    # -------------------------
    def train(self):
        if len(self.memory) < BATCH:
            return

        batch = random.sample(self.memory, BATCH)
        s, a, r, s2, d = zip(*batch)

        s = torch.FloatTensor(s)
        s2 = torch.FloatTensor(s2)
        a = torch.LongTensor(a).unsqueeze(1)
        r = torch.FloatTensor(r)
        d = torch.FloatTensor(d)

        q = self.policy(s).gather(1, a).squeeze()
        q_next = self.target(s2).max(1)[0]
        target = r + GAMMA * q_next * (1 - d)

        loss = nn.MSELoss()(q, target.detach())
        self.optimizer.zero_grad()
        loss.backward()
        self.optimizer.step()

    # -------------------------
    def loop(self):
        if self.scan is None:
            return

        state = self.get_state()
        crash = np.min(state) * MAX_RANGE < CRASH_DIST

        action = self.select_action(state)
        self.send_action(action)

        reward = -100.0 if crash else 1.0
        next_state = self.get_state()
        done = float(crash)

        self.memory.append((state, action, reward, next_state, done))
        self.train()

        self.step += 1

        if crash or self.step >= MAX_STEPS:
            self.reset_cli.call_async(Empty.Request())
            self.step = 0
            self.episode += 1
            self.epsilon = max(EPSILON_MIN, self.epsilon * EPSILON_DECAY)
            self.target.load_state_dict(self.policy.state_dict())

            self.get_logger().info(
                f"Ep {self.episode} | ε={self.epsilon:.2f}"
            )

            if self.episode > MAX_EPISODES:
                torch.save(self.policy.state_dict(), "dqn_blue_ign.pt")
                self.get_logger().info("✅ Entrenamiento terminado")
                rclpy.shutdown()

# -------------------------
def main():
    rclpy.init()
    node = DQNBlueTrainer()
    rclpy.spin(node)

if __name__ == '__main__':
    main()