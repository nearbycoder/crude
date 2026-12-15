// Compiled only in an isolated test bundle. Deliver synthesized NSEvents.
#import <sys/resource.h>
static void check(BOOL ok, NSString *what) {
    if (!ok) { NSLog(@"Failed %@",what); exit(1); }
}
static void mouse(NSWindow *w, Surface *v, NSEventType type, int x, int y) {
    NSPoint point = [v convertPoint:NSMakePoint(x,y) toView:nil];
    NSEvent *e = [NSEvent mouseEventWithType:type location:point modifierFlags:0 timestamp:0
         windowNumber:w.windowNumber context:nil eventNumber:0 clickCount:1 pressure:1];
    if (type==NSEventTypeLeftMouseDown) [v mouseDown:e];
    if (type==NSEventTypeLeftMouseDragged) [v mouseDragged:e];
    if (type==NSEventTypeLeftMouseUp) [v mouseUp:e];
}
static void key(NSWindow *w, NSString *s, int code, NSUInteger flags) {
    [(Surface *)w.contentView keyDown:[NSEvent keyEventWithType:NSEventTypeKeyDown location:NSZeroPoint modifierFlags:flags timestamp:0
        windowNumber:w.windowNumber context:nil characters:s charactersIgnoringModifiers:s isARepeat:NO keyCode:code]];
}
static void validate(NSWindow *w, Surface *v, NSString *dir) {
    NSString *draft = @"hello 👩🏾‍💻";
    if ([v.frameData[@"state"][5] length]) {
        check([v.frameData[@"state"][5] isEqual:draft] && [v.frameData[@"state"][0] intValue]==294,@"reopen");
        NSLog(@"Verified AppKit restore"); [w close]; return;
    }
    check(v.subviews.count == 0 && v.accessibilityChildren.count > 10,@"one canvas and AX projection");
    check([[(Action *)[v accessibilityFocusedUIElement] accessibilityLabel] isEqual:@"Message"],@"AX focus");
    NSLog(@"Surface %@ by %@",v.frameData[@"width"],v.frameData[@"height"]);
    [v send:17 a:254 b:200 c:0 d:1 text:nil];
    [v send:17 a:254 b:210 c:0 d:1 text:nil];
    check([v.frameData[@"cursor"] intValue]==3 && [v.frameData[@"focus"] intValue]==3,@"splitter cursor");
    mouse(w,v,NSEventTypeLeftMouseDown,254,200);
    mouse(w,v,NSEventTypeLeftMouseDragged,294,200);
    mouse(w,v,NSEventTypeLeftMouseUp,294,200);
    check([v.frameData[@"state"][0] intValue] == 294,@"drag");
    [w setContentSize:NSMakeSize(680,600)];
    check([v.frameData[@"width"] intValue] == 680,@"resize");
    [w setContentSize:NSMakeSize(1240,800)];
    int composeY = [v.frameData[@"height"] intValue]-120;
    mouse(w,v,NSEventTypeLeftMouseDown,390,composeY); mouse(w,v,NSEventTypeLeftMouseUp,390,composeY);
    NSLog(@"Composer click %@ x %@, focus %@", v.frameData[@"width"],v.frameData[@"height"],v.frameData[@"focus"]);
    check([v.frameData[@"focus"] intValue]==3,@"composer pointer");
    key(w,@"k",40,NSEventModifierFlagCommand);
    check([v.frameData[@"modal"] intValue]==1,@"shortcut");
    key(w,@"\033",53,0);
    NSLog(@"Escape returned to focus %@, modal %@", v.frameData[@"focus"],v.frameData[@"modal"]);
    check([v.frameData[@"focus"] intValue] == 3,@"restore focus");
    key(w,@"\t",48,0);
    check([v.frameData[@"focus"] intValue]!=3,@"traversal");
    Action *field = v.elements[@3];
    [field accessibilityPerformPress];
    check([v.frameData[@"focus"] intValue]==3,@"AX action");
    [field setAccessibilityValue:@"draft"];
    check([v.frameData[@"state"][5] isEqual:@"draft"],@"AX value");
    [field setAccessibilityValue:@"a\rb\r\nc\nd\ne"];
    int y = [v.frameData[@"height"] intValue] - 110;
    NSNumber *offset = v.frameData[@"scroll"][1];
    check([v.frameData[@"scroll"][3] intValue]==2,@"multiline draft");
    [v send:5 a:400 b:y c:0 d:40 text:nil];
    check([v.frameData[@"scroll"][3] intValue]==0 && [v.frameData[@"scroll"][1] isEqual:offset],@"inner scroll");
    [v send:5 a:400 b:y c:0 d:40 text:nil];
    check(![v.frameData[@"follow"] boolValue],@"outer scroll at boundary");
    [v send:5 a:400 b:300 c:1 d:40 text:nil];
    check([v.frameData[@"follow"] boolValue],@"return to end");
    [field setAccessibilityValue:@""];
    [v setMarkedText:@"試" selectedRange:NSMakeRange(1,0) replacementRange:NSMakeRange(NSNotFound,0)];
    check([v.frameData[@"preedit"] isEqual:@"試"],@"composition");
    [v insertText:draft replacementRange:NSMakeRange(NSNotFound,0)];
    check([v.frameData[@"state"][5] isEqual:draft],@"commit");
    [w setContentSize:NSMakeSize(1120,620)];
    check(NSEqualSizes(v.bounds.size,NSMakeSize(1120,620)),@"snapshot surface");
    [v send:5 a:460 b:340 c:0 d:80 text:nil];
    check(![v.frameData[@"follow"] boolValue],@"scroll");
    [[NSJSONSerialization dataWithJSONObject:v.frameData options:0 error:nil]
        writeToFile:[dir stringByAppendingPathComponent:@"frame.json"] atomically:YES];
    for (int scale = 1; scale <= 2; scale++) {
        NSSize size = NSMakeSize(1120,620);
        NSBitmapImageRep *bitmap = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
            pixelsWide:size.width*scale pixelsHigh:size.height*scale bitsPerSample:8 samplesPerPixel:4
            hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
        bitmap.size = size;
        [v cacheDisplayInRect:v.bounds toBitmapImageRep:bitmap];
        NSData *png = [bitmap representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
        check(png.length > 10000, @"snapshot");
        [png writeToFile:[dir stringByAppendingPathComponent:[NSString stringWithFormat:@"mac-%d.png",scale]] atomically:YES];
    }
    [v send:5 a:460 b:340 c:1 d:80 text:nil];
    [v send:10 a:3 b:[v.frameData[@"generation"] integerValue] c:2 d:0 text:@"Share this route with the field team."];
    [v send:1 a:1320 b:840 c:0 d:0 text:nil];
    [[NSJSONSerialization dataWithJSONObject:v.frameData options:0 error:nil]
        writeToFile:[dir stringByAppendingPathComponent:@"wide.json"] atomically:YES];
    // Exercise a viewport larger than the CI display with the live painter.
    NSBitmapImageRep *wide = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
        pixelsWide:2640 pixelsHigh:1680 bitsPerSample:8 samplesPerPixel:4
        hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
    [NSGraphicsContext saveGraphicsState];
    NSGraphicsContext *target = [NSGraphicsContext graphicsContextWithBitmapImageRep:wide];
    NSGraphicsContext.currentContext = [NSGraphicsContext graphicsContextWithCGContext:target.CGContext flipped:YES];
    CGContextTranslateCTM(target.CGContext,0,1680);
    CGContextScaleCTM(target.CGContext,2,-2);
    [v drawRect:NSMakeRect(0,0,1320,840)];
    [NSGraphicsContext restoreGraphicsState];
    [[wide representationUsingType:NSBitmapImageFileTypePNG properties:@{}]
        writeToFile:[dir stringByAppendingPathComponent:@"wide.png"] atomically:YES];
    [v send:10 a:3 b:[v.frameData[@"generation"] integerValue] c:2 d:0 text:draft];
    struct rusage memory;
    if (getrusage(RUSAGE_SELF,&memory)==0)
        NSLog(@"AppKit host peak RSS through three renders %ld bytes", memory.ru_maxrss);
    NSLog(@"Verified native window, pointer, shortcut, AX actions, text, scrolling and 1x/2x renders");
    [w close];
}
