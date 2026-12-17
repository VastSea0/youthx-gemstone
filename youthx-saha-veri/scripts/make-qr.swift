import AppKit
import CoreImage
import Foundation

let text = FileHandle.standardInput.readDataToEndOfFile()
guard !text.isEmpty, let filter = CIFilter(name: "CIQRCodeGenerator") else {
    exit(1)
}
filter.setValue(text, forKey: "inputMessage")
filter.setValue("M", forKey: "inputCorrectionLevel")
guard let image = filter.outputImage else {
    exit(1)
}
let scaled = image.transformed(by: CGAffineTransform(scaleX: 10, y: 10))
guard let bitmap = CIContext().createCGImage(scaled, from: scaled.extent),
      let png = NSBitmapImageRep(cgImage: bitmap).representation(using: .png, properties: [:]) else {
    exit(1)
}
FileHandle.standardOutput.write(png)
