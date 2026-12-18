import AVFoundation
import AppKit
struct E: Decodable { let t: Double; let clock, kind, text: String }
struct U: Decodable { let t: Double; let text: String }
struct P: Decodable { let name, kind: String; let updates: [U] }
struct D: Decodable { let from_, to: Double; let events, steps: [E]; let pinned: [P]; let title: String }
/// Usage: sidebyside <recording.mov> <events.json> <out.mp4> <video bits per second>
let a = CommandLine.arguments
let d = try JSONDecoder().decode(D.self, from: Data(contentsOf: URL(fileURLWithPath: a[2])))
/// With no log panel to draw, the frame is narrower: the phone and the current action only.
let plain = d.events.isEmpty && d.pinned.isEmpty && d.title.isEmpty
let W = plain ? 960 : 1600, H = 1080, PW = 500, fps = 15.0
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let vt = try await asset.loadTracks(withMediaType: .video)[0], at = try await asset.loadTracks(withMediaType: .audio)[0]
let range = CMTimeRange(start: CMTime(seconds: d.from_, preferredTimescale: 600), end: CMTime(seconds: d.to, preferredTimescale: 600))
let r = try AVAssetReader(asset: asset); r.timeRange = range
let vo = AVAssetReaderTrackOutput(track: vt, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA]); r.add(vo)
let ra = try AVAssetReader(asset: asset); ra.timeRange = range
let ao = AVAssetReaderTrackOutput(track: at, outputSettings: [AVFormatIDKey: kAudioFormatLinearPCM]); ra.add(ao)
let out = URL(fileURLWithPath: a[3]); try? FileManager.default.removeItem(at: out)
let w = try AVAssetWriter(outputURL: out, fileType: .mp4)
let vi = AVAssetWriterInput(mediaType: .video, outputSettings: [AVVideoCodecKey: AVVideoCodecType.hevc, AVVideoWidthKey: W, AVVideoHeightKey: H, AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: Int(a[4])!]])
let ad = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: vi, sourcePixelBufferAttributes: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA, kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
let ai = AVAssetWriterInput(mediaType: .audio, outputSettings: [AVFormatIDKey: kAudioFormatMPEG4AAC, AVSampleRateKey: 48000, AVNumberOfChannelsKey: 2, AVEncoderBitRateKey: 96000])
w.add(vi); w.add(ai); r.startReading(); ra.startReading(); w.startWriting(); w.startSession(atSourceTime: range.start)
let named: [String: NSColor] = ["error": .init(red: 1, green: 0.45, blue: 0.42, alpha: 1), "net": .init(red: 1, green: 0.8, blue: 0.3, alpha: 1), "screen": .init(red: 0.45, green: 0.8, blue: 1, alpha: 1), "info": .init(white: 0.78, alpha: 1)]
let palette: [NSColor] = [.init(red: 0.5, green: 0.85, blue: 0.6, alpha: 1), .init(red: 0.78, green: 0.66, blue: 1, alpha: 1), .init(red: 1, green: 0.72, blue: 0.5, alpha: 1), .init(red: 0.4, green: 0.87, blue: 0.87, alpha: 1), .init(red: 1, green: 0.65, blue: 0.85, alpha: 1), .init(red: 0.85, green: 0.85, blue: 0.5, alpha: 1), .init(red: 0.55, green: 0.72, blue: 1, alpha: 1)]
/// Kinds other than the four named ones get a palette colour in order of first appearance, the same for the whole video.
var assigned: [String: NSColor] = [:]
for kind in d.pinned.map(\.kind) + d.events.map(\.kind) where named[kind] == nil && assigned[kind] == nil { assigned[kind] = palette[assigned.count % palette.count] }
func tint(_ kind: String) -> NSColor { named[kind] ?? assigned[kind] ?? named["info"]! }
let amber = NSColor(red: 1, green: 0.8, blue: 0.3, alpha: 1), bold = NSFont.monospacedSystemFont(ofSize: 15, weight: .semibold)
let mono = NSFont.monospacedSystemFont(ofSize: 15, weight: .regular), cs = CGColorSpaceCreateDeviceRGB()
func txt(_ s: String, _ f: NSFont, _ c: NSColor) -> NSAttributedString { NSAttributedString(string: s, attributes: [.font: f, .foregroundColor: c]) }
var cur = vo.copyNextSampleBuffer(), next = vo.copyNextSampleBuffer(), audio = ao.copyNextSampleBuffer(), audioDone = false
let n = Int((d.to - d.from_) * fps)
for i in 0..<n { try autoreleasepool {
  let t = d.from_ + Double(i) / fps
  while let s = next, CMSampleBufferGetPresentationTimeStamp(s).seconds <= t { cur = s; next = vo.copyNextSampleBuffer() }
  while !audioDone { guard let s = audio else { ai.markAsFinished(); audioDone = true; break }
    guard CMSampleBufferGetPresentationTimeStamp(s).seconds <= t + 1 else { break }
    while !ai.isReadyForMoreMediaData { usleep(1000) }; ai.append(s); audio = ao.copyNextSampleBuffer() }
  while !vi.isReadyForMoreMediaData { usleep(1000) }
  var pb: CVPixelBuffer?; CVPixelBufferPoolCreatePixelBuffer(nil, ad.pixelBufferPool!, &pb); let p = pb!
  CVPixelBufferLockBaseAddress(p, []); defer { CVPixelBufferUnlockBaseAddress(p, []) }
  let c = CGContext(data: CVPixelBufferGetBaseAddress(p), width: W, height: H, bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(p), space: cs, bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
  c.setFillColor(CGColor(red: 0.07, green: 0.08, blue: 0.1, alpha: 1)); c.fill(CGRect(x: 0, y: 0, width: W, height: H)); c.interpolationQuality = .high
  if let s = cur, let b = CMSampleBufferGetImageBuffer(s) { CVPixelBufferLockBaseAddress(b, .readOnly)
    let bc = CGContext(data: CVPixelBufferGetBaseAddress(b), width: CVPixelBufferGetWidth(b), height: CVPixelBufferGetHeight(b), bitsPerComponent: 8, bytesPerRow: CVPixelBufferGetBytesPerRow(b), space: cs, bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue)!
    c.draw(bc.makeImage()!, in: CGRect(x: 0, y: 0, width: PW, height: H)); CVPixelBufferUnlockBaseAddress(b, .readOnly) }
  NSGraphicsContext.saveGraphicsState(); NSGraphicsContext.current = NSGraphicsContext(cgContext: c, flipped: false)
  let x = CGFloat(PW + 24), tw = CGFloat(W - PW - 48), step = d.steps.last { $0.t <= t } ?? d.steps.first
  txt("ACTION  \(step?.clock ?? "")", .systemFont(ofSize: 15, weight: .semibold), .init(white: 0.6, alpha: 1)).draw(at: NSPoint(x: x, y: 1036))
  let label = txt(step?.text ?? "", .systemFont(ofSize: 27, weight: .bold), .white)
  if plain { let h = ceil(label.boundingRect(with: NSSize(width: tw, height: 900), options: [.usesLineFragmentOrigin]).height); label.draw(with: NSRect(x: x, y: 1026 - h, width: tw, height: h), options: [.usesLineFragmentOrigin]) } else { label.draw(at: NSPoint(x: x, y: 996)) }
  txt(d.title, .systemFont(ofSize: 14), .init(white: 0.5, alpha: 1)).draw(at: NSPoint(x: x, y: 964))
  var top: CGFloat = 952
  for p in d.pinned {
    top -= 24
    let seen = p.updates.prefix { $0.t <= t }, color = tint(p.kind)
    txt(p.name, bold, color).draw(at: NSPoint(x: x, y: top))
    guard let last = seen.last else { continue }
    let age = t - last.t
    txt("x\(seen.count)", bold, .white).draw(at: NSPoint(x: x + 300, y: top))
    txt(age < 2 ? "live" : String(format: "%.0fs ago", age), mono, age < 2 ? tint("info") : amber).draw(at: NSPoint(x: x + 352, y: top))
    txt(last.text, mono, tint("info")).draw(with: NSRect(x: x + 430, y: top, width: tw - 430, height: 19), options: [.usesLineFragmentOrigin, .truncatesLastVisibleLine])
  }
  if !d.pinned.isEmpty { top -= 10; c.setFillColor(CGColor(gray: 0.3, alpha: 1)); c.fill(CGRect(x: x, y: top, width: tw, height: 1)); top -= 6 }
  var y: CGFloat = 18
  for e in d.events.reversed() where e.t <= t {
    let s = txt("\(e.clock) \(e.text)", mono, tint(e.kind).withAlphaComponent(d.pinned.isEmpty || e.t >= step?.t ?? 0 ? 1 : 0.6)), h = ceil(s.boundingRect(with: NSSize(width: tw, height: 900), options: [.usesLineFragmentOrigin]).height)
    guard y + h < top else { break }
    s.draw(with: NSRect(x: x, y: y, width: tw, height: h), options: [.usesLineFragmentOrigin]); y += h + 5 }
  NSGraphicsContext.restoreGraphicsState()
  ad.append(p, withPresentationTime: CMTime(seconds: t, preferredTimescale: 600)) } }
vi.markAsFinished(); if !audioDone { ai.markAsFinished() }
await w.finishWriting(); print(w.status == .completed ? "OK" : "FAILED \(String(describing: w.error))")
