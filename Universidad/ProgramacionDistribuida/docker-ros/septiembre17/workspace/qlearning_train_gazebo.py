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
