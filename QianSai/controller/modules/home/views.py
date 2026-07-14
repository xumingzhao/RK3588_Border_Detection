import threading
import time
from flask import session, render_template, request, redirect, url_for, Response, jsonify
from controller.modules.home import home_blu
from controller.utils.camera import VideoCamera
#import time
#import cv2

video_camera = None
global_frame = None
_camera_lock = threading.Lock()


def get_camera():
    """加锁单例：并发请求只创建一个 VideoCamera"""
    global video_camera
    if video_camera is None:
        with _camera_lock:
            if video_camera is None:
                video_camera = VideoCamera()
    return video_camera

# 服务启动即在后台预热摄像头与模型，避免首个用户打开页面时等待加载
threading.Thread(target=get_camera, daemon=True).start()

# 主页
@home_blu.route('/')
def index():
    # 模板渲染
    username = session.get("username")
    if not username:
        return redirect(url_for("user.login"))
    return render_template("index.html")

# 获取视频流
def video_stream():
    global global_frame
    video_camera = get_camera()

    while True:
        # 节流：约25fps推送，防止非阻塞get_frame导致全速灌流（闪屏/CPU拉满）
        time.sleep(0.04)
        frame = video_camera.get_frame()
        #end_time = time.time()
        #print('get_frame cost %f second' % (end_time - start_time))
        #time.sleep(0.01)
        if frame is not None:
            global_frame = frame
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n\r\n')
        else:
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + global_frame + b'\r\n\r\n')


# 视频流
@home_blu.route('/video_viewer')
def video_viewer():
    # 模板渲染
    username = session.get("username")
    if not username:
        return redirect(url_for("user.login"))
    return Response(video_stream(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


# 状态
@home_blu.route('/record_status', methods=['POST'])
def record_status():
    video_camera = get_camera()

    json = request.get_json()

    status = json['status']

    if status == "true":
        video_camera.start_record()
        return jsonify(result="started")
    else:
        video_camera.stop_record()
        return jsonify(result="stopped")


# 识别状态
@home_blu.route('/process_status', methods=['POST'])
def process_status():
    video_camera = get_camera()

    json = request.get_json()

    process_status = json["status"]

    if process_status == "true":
        video_camera.start_process()
        return jsonify(result="process")
    else:
        video_camera.stop_process()
        return jsonify(result="pause")

# 报警状态接口
@home_blu.route('/alert_status')
def alert_status():
    global video_camera
    if video_camera is None or not video_camera.is_process:
        return jsonify(fire=False, smoke=False, person=False)
    status = video_camera.get_alert_status()
    return jsonify(status)
