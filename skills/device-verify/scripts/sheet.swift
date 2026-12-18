import AVFoundation
import AppKit

/// Usage: sheet <out.png> <screenshot.png>...   or   sheet <out.png> <video> <second>...
/// Places screenshots, or frames of a video, side by side so one look covers a whole run.
let a = CommandLine.arguments
guard a.count > 2 else { print("usage"); exit(2) }
var images: [CGImage] = []
if a[2].hasSuffix(".png") {
    images = a.dropFirst(2).compactMap { NSImage(contentsOfFile: $0)?.cgImage(forProposedRect: nil, context: nil, hints: nil) }
} else {
    let generator = AVAssetImageGenerator(asset: AVURLAsset(url: URL(fileURLWithPath: a[2])))
    generator.requestedTimeToleranceBefore = .zero
    generator.requestedTimeToleranceAfter = .zero
    generator.appliesPreferredTrackTransform = true
    for second in a.dropFirst(3) { images.append(try await generator.image(at: CMTime(seconds: Double(second)!, preferredTimescale: 600)).image) }
}
guard let first = images.first else { print("no images"); exit(1) }
let h = a[2].hasSuffix(".png") ? 584 : min(first.height, 1080), w = first.width * h / first.height
let c = CGContext(data: nil, width: w * images.count, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
c.interpolationQuality = .high
for (i, image) in images.enumerated() { c.draw(image, in: CGRect(x: i * w, y: 0, width: w, height: h)) }
try NSBitmapImageRep(cgImage: c.makeImage()!).representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[1]))
