#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
------------------------------------------------------------------------------
项目名称: FreeAskWorld (VLN-Zero Baseline)
文件名称: vln_zero_baseline.py (原 bridge_ros_vln.py)
功能描述: 
    作为 VLN-Zero 的大脑（ROS 2 节点），负责：
    1. 接收 Unity 发送的 RGB 图像 (/camera/color/image_raw)。
    2. 调用 GPT-4o Agent 进行推理。
    3. 获取 Agent 输出的离散动作 ID (Action ID)。
    4. 【适配器模式】将 ID 翻译为 Unity 原生支持的文本指令 (SimulatorCommand)，
       实现 "Python Thinking (ID) -> ROS Message (String) -> Unity Execution"。

动作协议 (Action Protocol & Adapter Mapping):
    - ID 0: 🛑 Stop      -> method="stop", params=""
    - ID 1: ⬆️ Forward   -> method="forward", params="0.25" (标准步长 0.25m)
    - ID 2: ⬅️ Left      -> method="turnleft", params="15"   (标准角度 15度)
    - ID 3: ➡️ Right     -> method="turnright", params="15"  (标准角度 15度)

依赖项:
    - ROS 2 (rclpy)
    - simulator_messages (自定义消息包: SimulatorCommand.msg)
    - clean_agent (Agent 逻辑)
------------------------------------------------------------------------------
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Header
from rclpy.qos import qos_profile_sensor_data

# 🔥 [Change 1] 导入 SimulatorCommand 而不是 NavigationCommand
# 确保您已经在 WSL 中完成了 SimulatorCommand.msg 的编译
try:
    from simulator_messages.msg import SimulatorCommand
except ImportError:
    raise ImportError("❌ 未找到 simulator_messages 模块！请先在 ROS 工作空间中编译 SimulatorCommand.msg。")

import cv2
import numpy as np
import sys
import os
from unittest.mock import MagicMock

# 导入 Agent (假设 clean_agent.py 在 src 子目录下)
sys.path.append("src")
try:
    from clean_agent import MyGPTAgent
except ImportError:
    print("⚠️ 警告: 未找到 clean_agent.py，请检查路径。")

# ============================================================================
# 类定义: VLNBrain
# ============================================================================
class VLNBrain(Node):
    def __init__(self):
        """
        初始化 ROS 2 节点，设置订阅者和发布者，加载 Agent 模型。
        """
        super().__init__('vln_brain_node')
        
        # --- 配置参数 ---
        self.topic_sub_image = '/camera/color/image_raw'
        # 🔥 注意：话题名必须与 Unity VlnMessageCenter.cs 中的 subCommandTopic 一致
        self.topic_pub_cmd = '/simulator_msg/simulator_command' 
        self.queue_size = 10
        
        self.get_logger().info(">>> [System] VLN-Zero (String Adapter Mode) 启动中...")

        # --- 🔥 [Change 2] 动作翻译字典 (ID -> Method, Params) ---
        # 这里的字符串必须严格对应 Unity 端 BenchmarkPlayer.cs 的解析逻辑
        self.ACTION_MAP = {
            0: ("stop", ""),
            1: ("forward", "1"),  # ID 1 -> 前进 0.5米
            2: ("turnleft", "30"),   # ID 2 -> 左转 30度
            3: ("turnright", "30")   # ID 3 -> 右转 30度
        }

        # --- 初始化 Agent ---
        self.magic_env = MagicMock()
        try:
            self.agent = MyGPTAgent("eval_results")
            self.get_logger().info("✅ [System] GPT-4o Agent 加载成功")
        except Exception as e:
            self.get_logger().error(f"❌ [System] Agent 加载失败: {e}")
            raise e

        # --- ROS 通信接口 ---
        
        # 1. 订阅者: 接收视觉传感器数据
        self.create_subscription(
            Image, 
            self.topic_sub_image, 
            self.listener_callback, 
           qos_profile=qos_profile_sensor_data
        )
        
        # 2. 发布者: 发送导航控制指令
        # 🔥 [Change 3] 发布 SimulatorCommand 类型
        self.publisher_ = self.create_publisher(
            SimulatorCommand, 
            self.topic_pub_cmd, 
            self.queue_size
        )

        self.get_logger().info(f"   - 👁️ 视觉订阅: {self.topic_sub_image}")
        self.get_logger().info(f"   - 🎮 控制发布: {self.topic_pub_cmd} (Type: SimulatorCommand)")
        self.get_logger().info("✅ [System] 大脑已就绪，准备向 Unity 发送文本指令...")

    def listener_callback(self, msg):
        """
        回调函数: 当收到图像时触发。
        流程: Decode Image -> Construct Observation -> Agent Act -> Translate & Publish
        """
        try:
            # ----------------------------------------------------------------
            # 1. 图像解码 (Image Decoding)
            # ----------------------------------------------------------------
            np_arr = np.frombuffer(msg.data, dtype=np.uint8)
            
            # 根据编码格式重塑数组
            if msg.encoding == "rgb8":
                img = np_arr.reshape((msg.height, msg.width, 3))
            elif msg.encoding == "rgba8":
                img = np_arr.reshape((msg.height, msg.width, 4))[:, :, :3]
            elif msg.encoding == "bgr8":
                img_bgr = np_arr.reshape((msg.height, msg.width, 3))
                img = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            else:
                img = np_arr.reshape((msg.height, msg.width, -1))

            # ----------------------------------------------------------------
            # 2. 构造观察空间 (Construct Observation)
            # ----------------------------------------------------------------
            h, w, _ = img.shape
            obs = {
                "rgb": img, 
                "depth": np.zeros((h, w, 1), dtype=np.uint8), # 占位符
                "instruction": {
                    "text": "Go forward and find the target.", 
                    "instruction_id": "0", 
                    "trajectory_id": "0"
                },
                "gps": [0, 0], 
                "compass": [0], 
                "heading": 0,
                "top_down_map_vlnce": np.zeros((100, 100), dtype=np.uint8),
                "panoramic_rgb": img, 
                "panoramic_depth": np.zeros((h, w, 1), dtype=np.uint8)
            }
            
            info = {
                "observation": obs, 
                "top_down_map_vlnce": np.zeros((100, 100), dtype=np.uint8)
            }

            # ----------------------------------------------------------------
            # 3. 智能体推理 (Agent Inference)
            # ----------------------------------------------------------------
            print(f"🧠 [Think] 正在分析当前帧...", end="\r")
            
            # 调用 Agent 获取动作
            result = self.agent.act(obs, info, "ros_run", self.magic_env)
            
           # ----------------------------------------------------------------
            # [Enhanced] 鲁棒性动作提取与验证
            # ----------------------------------------------------------------
            raw_action = 0
            if isinstance(result, dict):
                raw_action = result.get('action', 0)
            else:
                raw_action = result
            
            try:
                action_id = int(raw_action)
            except (ValueError, TypeError):
                print(f"❌ [Error] 动作 ID 无效: {raw_action}, 强制重置为 0 (Stop)")
                action_id = 0

            # 🛡️ 安全检查：确保 ID 在有效范围内 (0-3)
            # 如果 GPT 幻觉输出了 4 或 5，我们将其映射为 Stop，防止 Unity 端报错
            if action_id not in self.ACTION_MAP:
                print(f"⚠️ [Warning] 未知动作 ID: {action_id}, 强制映射为 0 (Stop)")
                action_id = 0

            # ----------------------------------------------------------------
            # 4. 翻译并发布指令 (Translate & Publish)
            # ----------------------------------------------------------------
            self.send_string_command(action_id)
        except Exception as e:
            if "PromptTokensDetails" not in str(e):
                self.get_logger().error(f"❌ [Error] 处理帧时发生异常: {e}")

    def send_string_command(self, action_id):
        """
        [适配器核心] 将离散 ID 转换为 Unity BenchmarkPlayer.cs 能识别的 SimulatorCommand 文本格式。
        """
        cmd = SimulatorCommand()
        cmd.header = Header()
        cmd.header.stamp = self.get_clock().now().to_msg()
        
        # 查字典：ID -> (method, params)
        method_name, method_params = self.ACTION_MAP.get(action_id, ("stop", ""))
        
        # 填入 Unity 期待的字段
        cmd.method = method_name
        cmd.method_params = method_params

        # 打印可视化日志
        action_icon = {0:"🛑", 1:"⬆️", 2:"⬅️", 3:"➡️"}.get(action_id, "❓")
        print(f"⚡ [Action] {action_icon} ID:{action_id} -> Send: method='{method_name}', params='{method_params}'")
        
        self.publisher_.publish(cmd)


# ============================================================================
# 主入口 (Main Entry)
# ============================================================================
def main(args=None):
    rclpy.init(args=args)
    node = VLNBrain()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('🛑 节点已手动停止')
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()