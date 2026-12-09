import Foundation
import Vision

for name in CommandLine.arguments.dropFirst() {
    try autoreleasepool {
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.recognitionLanguages = ["zh-Hans", "en-US"]
        try VNImageRequestHandler(url: URL(fileURLWithPath: name)).perform([request])
        let lines: [[String: Any]] = (request.results ?? []).compactMap { observation in
            guard let result = observation.topCandidates(1).first else { return nil }
            return ["text": result.string, "confidence": result.confidence,
                    "y": 1.0 - observation.boundingBox.midY]
        }
        let row: [String: Any] = ["file": URL(fileURLWithPath: name).lastPathComponent, "lines": lines]
        let data = try JSONSerialization.data(withJSONObject: row)
        print(String(decoding: data, as: UTF8.self))
    }
}
