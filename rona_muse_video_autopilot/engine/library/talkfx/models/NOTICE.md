# Models used by studio/talkfx

- `yunet.onnx` - YuNet face detector, `face_detection_yunet_2023mar` from OpenCV Zoo (https://github.com/opencv/opencv_zoo,
  models/face_detection_yunet), MIT License, Copyright (c) 2020 Shiqi Yu. 232,589 bytes,
  sha256 8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4.
- `selfie_segmenter.tflite` - MediaPipe Selfie Segmenter (square input 256x256), Google,
  https://ai.google.dev/edge/mediapipe/solutions/vision/image_segmenter, Apache License 2.0
  (https://www.apache.org/licenses/LICENSE-2.0; full text next to it: LICENSE-Apache-2.0.txt). 249,537 bytes,
  sha256 191ac9529ae506ee0beefa6b2c945a172dab9d07d1e802a290a4e4038226658b. Used unmodified.

Both files are data read by OpenCV (cv2.FaceDetectorYN, cv2.dnn.readNetFromTFLite); no code from them runs. They came with
claude-video-effects (MIT, see studio/talkfx/LICENSES-third-party.md), which took them from the sources above.

YuNet's licence (MIT), kept with the model as it requires:

```
MIT License

Copyright (c) 2020 Shiqi Yu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
