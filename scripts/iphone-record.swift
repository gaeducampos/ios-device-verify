import AVFoundation
import CoreMediaIO

/// Usage: iphone-record <device name part> <out.mov> <max seconds>. Prints `RECORDING <epoch>` when the first frame is written; stops early on SIGINT or SIGTERM.
setvbuf(stdout, nil, _IOLBF, 0)
func fail(_ m: String) -> Never { print("ERROR", m); exit(1) }
let a = CommandLine.arguments
guard a.count == 4, let limit = Double(a[3]) else { fail("usage") }

final class Delegate: NSObject, AVCaptureFileOutputRecordingDelegate {
    func fileOutput(_ o: AVCaptureFileOutput, didStartRecordingTo u: URL, from c: [AVCaptureConnection]) { print("RECORDING", Date().timeIntervalSince1970) }
    func fileOutput(_ o: AVCaptureFileOutput, didFinishRecordingTo u: URL, from c: [AVCaptureConnection], error: Error?) {
        let ok = error == nil || ((error as NSError?)?.userInfo[AVErrorRecordingSuccessfullyFinishedKey] as? Bool ?? false)
        print(ok ? "SAVED \(u.path)" : "ERROR \(error!)"); exit(ok ? 0 : 1)
    }
}
var addr = CMIOObjectPropertyAddress(mSelector: CMIOObjectPropertySelector(kCMIOHardwarePropertyAllowScreenCaptureDevices), mScope: CMIOObjectPropertyScope(kCMIOObjectPropertyScopeGlobal), mElement: CMIOObjectPropertyElement(kCMIOObjectPropertyElementMain))
var allow: UInt32 = 1
CMIOObjectSetPropertyData(CMIOObjectID(kCMIOObjectSystemObject), &addr, 0, nil, UInt32(MemoryLayout<UInt32>.size), &allow)
for t in [AVMediaType.video, .audio] {
    var r: Bool?
    AVCaptureDevice.requestAccess(for: t) { g in DispatchQueue.main.async { r = g } }
    while r == nil { RunLoop.main.run(until: Date().addingTimeInterval(0.1)) }
    print("access", t.rawValue, r!)
    guard r! else { fail("\(t.rawValue) access was refused") }
}
var device: AVCaptureDevice?
for _ in 0..<20 where device == nil {
    RunLoop.main.run(until: Date().addingTimeInterval(0.5))
    device = AVCaptureDevice.DiscoverySession(deviceTypes: [.external], mediaType: .muxed, position: .unspecified).devices.first { $0.localizedName.contains(a[1]) }
}
guard let device else { fail("no capture device matches \(a[1])") }
let session = AVCaptureSession(), output = AVCaptureMovieFileOutput(), delegate = Delegate()
do {
    let input = try AVCaptureDeviceInput(device: device)
    guard session.canAddInput(input) else { fail("cannot add input") }
    session.addInput(input)
} catch { fail("\(error)") }
guard session.canAddOutput(output) else { fail("cannot add output") }
session.addOutput(output)
session.startRunning()
RunLoop.main.run(until: Date().addingTimeInterval(2))
output.maxRecordedDuration = CMTime(seconds: limit, preferredTimescale: 600)
output.startRecording(to: URL(fileURLWithPath: a[2]), recordingDelegate: delegate)
var sources: [DispatchSourceSignal] = []
for s in [SIGINT, SIGTERM] {
    signal(s, SIG_IGN)
    let src = DispatchSource.makeSignalSource(signal: s, queue: .main)
    src.setEventHandler { output.stopRecording() }
    src.resume(); sources.append(src)
}
RunLoop.main.run()
