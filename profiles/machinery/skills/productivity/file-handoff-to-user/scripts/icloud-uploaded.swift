// icloud-uploaded.swift — prove whether files in an iCloud Drive (CloudDocs) path
// have actually been uploaded, per path, with three outcomes.
//
//   swift icloud-uploaded.swift <path> [<path> ...]
//
// Output: one line per path — UPLOADED / NOT-UPLOADED / CANNOT-CHECK <reason>
// Exit:   0 = every path read UPLOADED
//         1 = at least one NOT-UPLOADED (a real failure)
//         2 = no failure, but at least one CANNOT-CHECK (blocked, not a verdict)
//         3 = usage error
//
// Why a script: `mdls -name kMDItemIsUploaded` returns null on fresh writes
// (Spotlight lags), `brctl status` reports download state only, and the macOS SDK
// has no .ubiquitousItemIsUploaded URLResourceKey member — the key must be built
// from its raw string. This is the check that actually answers the question.

import Foundation

let paths = Array(CommandLine.arguments.dropFirst())
guard !paths.isEmpty else {
    FileHandle.standardError.write("usage: swift icloud-uploaded.swift <path> [<path> ...]\n".data(using: .utf8)!)
    exit(3)
}

let uploadedKey = URLResourceKey(rawValue: "NSURLUbiquitousItemIsUploadedKey")
var anyNotUploaded = false
var anyUnknown = false

for path in paths {
    let url = URL(fileURLWithPath: path)
    let name = url.lastPathComponent

    guard FileManager.default.fileExists(atPath: url.path) else {
        print("CANNOT-CHECK \(name): no such file")
        anyUnknown = true
        continue
    }

    do {
        let values = try url.resourceValues(forKeys: [uploadedKey])
        if let uploaded = values.allValues[uploadedKey] as? Bool {
            print("\(uploaded ? "UPLOADED" : "NOT-UPLOADED") \(name)")
            if !uploaded { anyNotUploaded = true }
        } else {
            print("CANNOT-CHECK \(name): iCloud returned no upload state (is the path inside a CloudDocs container?)")
            anyUnknown = true
        }
    } catch {
        print("CANNOT-CHECK \(name): \(error.localizedDescription)")
        anyUnknown = true
    }
}

exit(anyNotUploaded ? 1 : (anyUnknown ? 2 : 0))
