from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.core.window import Window
from kivy.clock import Clock
import requests
import re
import subprocess
import concurrent.futures
import threading

Window.clearcolor = (0.07, 0.07, 0.07, 1)

ROUTER_IP = "http://192.168.2.1"
USERNAME = "admin"
PASSWORD = "1234"

session = requests.Session()
session.auth = (USERNAME, PASSWORD)

class WiFiManagerApp(App):
    def build(self):
        self.selected_device = None
        root = BoxLayout(orientation='vertical', padding=12, spacing=8)

        root.add_widget(Label(text="EDIMAX Wi-Fi Manager", font_size='20sp', bold=True, color=(0, 0.9, 0.46, 1), size_hint_y=0.08))

        btn_slow = Button(text="SLOW SPEED (Save Data - 11b)", background_color=(1, 0.6, 0, 1), bold=True, size_hint_y=0.08)
        btn_slow.bind(on_press=lambda x: self.run_bg(self.set_wifi_speed, "1"))
        root.add_widget(btn_slow)

        btn_fast = Button(text="FULL SPEED (Normal - b/g/n)", background_color=(0.13, 0.59, 0.95, 1), bold=True, size_hint_y=0.08)
        btn_fast.bind(on_press=lambda x: self.run_bg(self.set_wifi_speed, "9"))
        root.add_widget(btn_fast)

        btn_scan = Button(text="[ Scan & Refresh Devices ]", background_color=(0, 0.78, 0.33, 1), bold=True, size_hint_y=0.08)
        btn_scan.bind(on_press=lambda x: self.run_bg(self.scan_devices))
        root.add_widget(btn_scan)

        self.scroll = ScrollView(size_hint_y=0.44)
        self.dev_list = GridLayout(cols=1, spacing=5, size_hint_y=None)
        self.dev_list.bind(minimum_height=self.dev_list.setter('height'))
        self.scroll.add_widget(self.dev_list)
        root.add_widget(self.scroll)

        btn_block = Button(text="BLOCK SELECTED DEVICE", background_color=(0.83, 0.18, 0.18, 1), bold=True, size_hint_y=0.08)
        btn_block.bind(on_press=self.block_selected)
        root.add_widget(btn_block)

        btn_manual = Button(text="BLOCK BY MANUAL MAC", background_color=(0.56, 0.14, 0.67, 1), bold=True, size_hint_y=0.08)
        btn_manual.bind(on_press=self.open_manual_block)
        root.add_widget(btn_manual)

        btn_unblock = Button(text="UNBLOCK ALL DEVICES", background_color=(0.3, 0.3, 0.3, 1), bold=True, size_hint_y=0.08)
        btn_unblock.bind(on_press=lambda x: self.run_bg(self.unblock_all))
        root.add_widget(btn_unblock)

        self.run_bg(self.scan_devices)
        return root

    def run_bg(self, func, *args):
        threading.Thread(target=func, args=args, daemon=True).start()

    def show_msg(self, title, msg):
        def _show(dt):
            popup = Popup(title=title, content=Label(text=msg), size_hint=(0.85, 0.35))
            popup.open()
        Clock.schedule_once(_show)

    def ping_ip(self, ip):
        try:
            res = subprocess.run(["ping", "-c", "1", "-W", "1", ip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return ip if res.returncode == 0 else None
        except:
            return None

    def scan_devices(self):
        Clock.schedule_once(lambda dt: self.dev_list.clear_widgets())
        Clock.schedule_once(lambda dt: self.dev_list.add_widget(Label(text="Scanning Wi-Fi...", size_hint_y=None, height=40)))

        found_ips = set()
        ip_to_mac = {}
        router_mac = "74:DA:38:46:FB:2C"

        all_ips = [f"192.168.2.{i}" for i in range(2, 255)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=50) as ex:
            for active in ex.map(self.ping_ip, all_ips):
                if active:
                    found_ips.add(active)

        try:
            out = subprocess.check_output(["ip", "neigh"], stderr=subprocess.DEVNULL).decode()
            for line in out.splitlines():
                m_ip = re.search(r'(192\.168\.2\.\d+)', line)
                m_mac = re.search(r'([0-9a-fA-F]{2}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2}:[0-9a-fA-F]{2})', line)
                if m_ip and m_mac and m_mac.group(1).upper() != router_mac:
                    ip_to_mac[m_ip.group(1)] = m_mac.group(1).upper()
        except:
            pass

        def _update(dt):
            self.dev_list.clear_widgets()
            self.selected_device = None
            for ip in sorted(found_ips, key=lambda x: int(x.split(".")[-1])):
                mac = ip_to_mac.get(ip, "Protected MAC")
                btn = Button(text=f"{ip}  |  {mac}", size_hint_y=None, height=48, background_color=(0.2, 0.2, 0.2, 1))
                btn.bind(on_press=lambda instance, i=ip, m=mac: self.select_dev(instance, i, m))
                self.dev_list.add_widget(btn)

        Clock.schedule_once(_update)

    def select_dev(self, btn_instance, ip, mac):
        for child in self.dev_list.children:
            child.background_color = (0.2, 0.2, 0.2, 1)
        btn_instance.background_color = (0.83, 0.18, 0.18, 1)
        self.selected_device = (ip, mac)

    def set_wifi_speed(self, mode_val):
        try:
            r = session.get(f"{ROUTER_IP}/basic/home_wlan.htm", timeout=5)
            ssid_m = re.search(r'name=["\']ESSID["\'][^>]*value=["\']([^"\']*)["\']', r.text, re.I)
            ssid = ssid_m.group(1) if ssid_m else "Edimax"
            payload = {"WLAN": "1", "wlan_APenable": "1", "WirelessMode": mode_val, "ESSID": ssid}
            res = session.post(f"{ROUTER_IP}/Forms/home_wlan_1", data=payload, timeout=5)
            if res.status_code == 200:
                self.show_msg("Success", "Wi-Fi Speed Updated!")
        except Exception as e:
            self.show_msg("Error", str(e))

    def send_block(self, mac):
        try:
            payload = {"AccessFlag": "2", "WLAN_MAC_ADDR0": mac}
            res = session.post(f"{ROUTER_IP}/Forms/home_wlan_1", data=payload, timeout=5)
            if res.status_code == 200:
                self.show_msg("Blocked", f"Blocked:\n{mac}")
        except Exception as e:
            self.show_msg("Error", str(e))

    def block_selected(self, instance):
        if not self.selected_device:
            self.show_msg("Alert", "Select a device first!")
            return
        ip, mac = self.selected_device
        if ":" not in mac:
            self.show_msg("Alert", f"MAC hidden for {ip}.\nUse Manual MAC button.")
            return
        self.run_bg(self.send_block, mac)

    def open_manual_block(self, instance):
        box = BoxLayout(orientation='vertical', padding=10, spacing=10)
        ti = TextInput(hint_text="AA:BB:CC:11:22:33", multiline=False)
        btn = Button(text="BLOCK NOW", background_color=(0.83, 0.18, 0.18, 1))
        box.add_widget(ti)
        box.add_widget(btn)
        popup = Popup(title="Enter MAC Address", content=box, size_hint=(0.85, 0.35))
        btn.bind(on_press=lambda x: (popup.dismiss(), self.run_bg(self.send_block, ti.text.strip().replace("-", ":").upper())))
        popup.open()

    def unblock_all(self):
        try:
            res = session.post(f"{ROUTER_IP}/Forms/home_wlan_1", data={"AccessFlag": "0"}, timeout=5)
            if res.status_code == 200:
                self.show_msg("Success", "All Devices Unblocked!")
        except Exception as e:
            self.show_msg("Error", str(e))

if __name__ == "__main__":
    WiFiManagerApp().run()
