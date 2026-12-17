// Capture only. The board grants one frame at a time over the SSH return pipe.
#import <Cocoa/Cocoa.h>
#import <AVFoundation/AVFoundation.h>
#import <poll.h>
#import <unistd.h>

@interface Sender : NSObject <NSApplicationDelegate, AVCaptureVideoDataOutputSampleBufferDelegate>
@end
@implementation Sender {
    NSWindow *window;
    NSTextField *status;
    AVCaptureSession *session;
    NSTask *ssh;
    NSPipe *frames, *credits;
    dispatch_queue_t cameraQueue;
    BOOL stopping;
    unsigned count;
}
- (void)message:(NSString *)text {
    dispatch_async(dispatch_get_main_queue(), ^{
        self->status.stringValue = text;
        NSLog(@"%@", text);
    });
}
- (void)stop {
    if (stopping) return;
    stopping = YES;
    if (ssh.running) [ssh terminate];
    dispatch_async(cameraQueue, ^{ [self->session stopRunning]; });
}
- (void)fail:(NSString *)error {
    dispatch_async(dispatch_get_main_queue(), ^{
        if (!self->stopping) {
            [self message:error];
            [self stop];
        }
    });
}
- (void)applicationDidFinishLaunching:(NSNotification *)n {
    cameraQueue = dispatch_queue_create("org.youthx.capture", DISPATCH_QUEUE_SERIAL);
    window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,355,112)
        styleMask:NSWindowStyleMaskTitled|NSWindowStyleMaskClosable|NSWindowStyleMaskMiniaturizable
        backing:NSBackingStoreBuffered defer:NO];
    window.title = @"YouthX Kamera · MacBook → Gemstone";
    window.releasedWhenClosed = NO;
    status = [NSTextField wrappingLabelWithString:@"Kamera izni bekleniyor…"];
    status.frame = NSMakeRect(18,54,320,40);
    [window.contentView addSubview:status];
    NSButton *stop = [NSButton buttonWithTitle:@"Aktarımı durdur ve kapat" target:NSApp action:@selector(terminate:)];
    stop.frame = NSMakeRect(15,12,230,32);
    [window.contentView addSubview:stop];
    [window center];
    [window makeKeyAndOrderFront:nil];
    [NSApp activateIgnoringOtherApps:YES];
    [AVCaptureDevice requestAccessForMediaType:AVMediaTypeVideo completionHandler:^(BOOL allowed) {
        if (!allowed) {
            [self fail:@"Kamera izni verilmedi. Sistem Ayarları → Gizlilik ve Güvenlik → Kamera"];
            return;
        }
        dispatch_async(dispatch_get_main_queue(), ^{ [self connect]; });
    }];
}
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)app { return YES; }
- (void)applicationWillTerminate:(NSNotification *)n { [self stop]; }
- (void)connect {
    AVCaptureDevice *cam = [AVCaptureDevice defaultDeviceWithDeviceType:AVCaptureDeviceTypeBuiltInWideAngleCamera
        mediaType:AVMediaTypeVideo position:AVCaptureDevicePositionUnspecified];
    if (!cam) { [self fail:@"MacBook dahili kamerası bulunamadı."]; return; }
    NSError *err = nil;
    AVCaptureDeviceInput *input = [AVCaptureDeviceInput deviceInputWithDevice:cam error:&err];
    if (!input) { [self fail:err.localizedDescription]; return; }
    session = [AVCaptureSession new];
    if (![session canAddInput:input]) { [self fail:@"Kamera açılamadı."]; return; }
    [session addInput:input];
    if (![session canSetSessionPreset:AVCaptureSessionPreset640x480]) {
        [self fail:@"Kamera 640×480 desteklemiyor."]; return;
    }
    session.sessionPreset = AVCaptureSessionPreset640x480;
    AVCaptureVideoDataOutput *out = [AVCaptureVideoDataOutput new];
    out.videoSettings = @{(id)kCVPixelBufferPixelFormatTypeKey:@(kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange),
                          (id)kCVPixelBufferWidthKey:@640, (id)kCVPixelBufferHeightKey:@480};
    out.alwaysDiscardsLateVideoFrames = YES;
    [out setSampleBufferDelegate:self queue:cameraQueue];
    if (![session canAddOutput:out]) { [self fail:@"Ham görüntü çıkışı açılamadı."]; return; }
    [session addOutput:out];
    // Adding an output can renegotiate the session preset on macOS.
    // Pin the built-in device's native NV12 mode after graph construction.
    AVCaptureDeviceFormat *selected = nil;
    for (AVCaptureDeviceFormat *format in cam.formats) {
        CMVideoDimensions dims = CMVideoFormatDescriptionGetDimensions(format.formatDescription);
        if (dims.width == 640 && dims.height == 480 &&
            CMFormatDescriptionGetMediaSubType(format.formatDescription) == kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange) {
            selected = format;
            break;
        }
    }
    if (!selected || ![cam lockForConfiguration:&err]) {
        [self fail:@"Dahili kamera 640×480 biçiminde başlatılamadı."]; return;
    }
    cam.activeFormat = selected;
    [cam unlockForConfiguration];
    NSLog(@"Selected camera format: %@", cam.activeFormat);
    frames = [NSPipe pipe]; credits = [NSPipe pipe];
    ssh = [NSTask new];
    ssh.executableURL = [NSURL fileURLWithPath:@"/usr/bin/ssh"];
    ssh.arguments = @[@"-T", @"-oBatchMode=yes", @"-oConnectTimeout=6", @"-oServerAliveInterval=3",
        @"-oServerAliveCountMax=2", @"-oCompression=no", @"-oHostName=192.168.7.2", @"gemstone",
        @"cd ~/youthx-gemstone/takimlar/youthx && exec ./scripts/mac-kaynak.sh"];
    ssh.standardInput = frames;
    ssh.standardOutput = credits;
    __weak Sender *owner = self;
    ssh.terminationHandler = ^(NSTask *task) { [owner fail:@"Gemstone bağlantısı kapandı. Kamera durduruldu."]; };
    if (![ssh launchAndReturnError:&err]) { [self fail:err.localizedDescription]; return; }
    [self message:@"Gemstone modelinin hazır olması bekleniyor…"];
    dispatch_async(cameraQueue, ^{ [self->session startRunning]; });
}
- (void)captureOutput:(AVCaptureOutput *)out didOutputSampleBuffer:(CMSampleBufferRef)sample
       fromConnection:(AVCaptureConnection *)conn {
    struct pollfd p = {credits.fileHandleForReading.fileDescriptor, POLLIN, 0};
    if (poll(&p,1,0) <= 0) return;
    char request;
    if (read(p.fd,&request,1)!=1 || request!='F') {
        [self fail:@"Gemstone kamera isteği sonlandı."]; return;
    }
    CVPixelBufferRef image = CMSampleBufferGetImageBuffer(sample);
    if (!image || CVPixelBufferGetPixelFormatType(image)!=kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange ||
        CVPixelBufferGetWidth(image)!=640 || CVPixelBufferGetHeight(image)!=480 ||
        CVPixelBufferLockBaseAddress(image,kCVPixelBufferLock_ReadOnly)!=kCVReturnSuccess) {
        if (image) NSLog(@"Camera %zux%zu format=%08x planes=%zu", CVPixelBufferGetWidth(image),
            CVPixelBufferGetHeight(image), CVPixelBufferGetPixelFormatType(image), CVPixelBufferGetPlaneCount(image));
        [self fail:@"Beklenmeyen kamera biçimi."]; return;
    }
    // Remove byte padding only. Do not crop, resize, encode or convert colors.
    NSMutableData *packet = [NSMutableData dataWithLength:640*480*3/2];
    uint8_t *dst = packet.mutableBytes;
    for (int i=0; i<2; ++i) {
        const uint8_t *src = CVPixelBufferGetBaseAddressOfPlane(image,i);
        size_t stride = CVPixelBufferGetBytesPerRowOfPlane(image,i);
        for (int y=0; y<(i?240:480); ++y, dst+=640) memcpy(dst,src+y*stride,640);
    }
    CVPixelBufferUnlockBaseAddress(image,kCVPixelBufferLock_ReadOnly);
    NSError *err = nil;
    if (![frames.fileHandleForWriting writeData:packet error:&err]) { [self fail:err.localizedDescription]; return; }
    if (++count % 90 == 1)
        [self message:[NSString stringWithFormat:@"Canlı · 640×480 · %u kare aktarıldı\nDenetim Gemstone ekranında.",count]];
}
@end
int main(void) {
    @autoreleasepool {
        signal(SIGPIPE,SIG_IGN);
        NSApplication *app = [NSApplication sharedApplication];
        [app setActivationPolicy:NSApplicationActivationPolicyRegular];
        static Sender *delegate;
        delegate = [Sender new];
        app.delegate = delegate;
        [app run];
    }
}
