// One flipped AppKit surface. No product widgets, document layout or reducer.
// ShoalCore owns hit tests, tab order, text boundaries and display lists.
#import <AppKit/AppKit.h>

static NSColor *color(NSNumber *value) {
    unsigned v = value.unsignedIntValue;
    return [NSColor colorWithSRGBRed:((v >> 16) & 255)/255.0 green:((v >> 8) & 255)/255.0
                                 blue:(v & 255)/255.0 alpha:1];
}
static NSRect rect(NSArray *a, int i) {
    return NSMakeRect([a[i] doubleValue], [a[i+1] doubleValue], [a[i+2] doubleValue], [a[i+3] doubleValue]);
}
// All paths, positions and stroke choices come from the Oil display list.
static NSPoint nextPoint(NSScanner *scan, NSRect r, CGFloat sx, CGFloat sy) {
    double x=0,y=0;
    if (![scan scanDouble:&x] || ![scan scanDouble:&y]) exit(2);
    return NSMakePoint(NSMinX(r)+x*sx, NSMinY(r)+y*sy);
}
static void paintPath(NSArray *op, NSRect r) {
    NSBezierPath *path = [NSBezierPath bezierPath];
    NSScanner *scan = [NSScanner scannerWithString:op[9]];
    CGFloat sx = r.size.width/[op[5] doubleValue], sy = r.size.height/[op[6] doubleValue];
    while (!scan.isAtEnd) {
        if ([scan scanString:@"M" intoString:nil]) [path moveToPoint:nextPoint(scan,r,sx,sy)];
        else if ([scan scanString:@"L" intoString:nil]) [path lineToPoint:nextPoint(scan,r,sx,sy)];
        else if ([scan scanString:@"C" intoString:nil]) {
            NSPoint a=nextPoint(scan,r,sx,sy);
            NSPoint b=nextPoint(scan,r,sx,sy);
            [path curveToPoint:nextPoint(scan,r,sx,sy) controlPoint1:a controlPoint2:b];
        } else if ([scan scanString:@"Z" intoString:nil]) [path closePath];
        else exit(2);
    }
    [color(op[8]) set];
    if ([op[7] intValue]) {
        path.lineWidth=[op[7] doubleValue]/10.0;
        path.lineJoinStyle=NSLineJoinStyleRound;
        path.lineCapStyle=NSLineCapStyleRound;
        [path stroke];
    } else [path fill];
}
static NSInteger mods(NSEvent *e) {
    NSUInteger f = e.modifierFlags;
    return !!(f & NSEventModifierFlagShift) + 2*!!(f & (NSEventModifierFlagCommand | NSEventModifierFlagControl))
        + 4*!!(f & NSEventModifierFlagOption);
}
static NSInteger virtualKey(NSEvent *e) {
    switch (e.keyCode) {
        case 36: case 76: return 13;
        case 48: return 9;
        case 51: return 8;
        case 53: return 27;
        case 117: return 46;
        case 123: return 37;
        case 124: return 39;
        case 125: return 40;
        case 126: return 38;
        case 115: return 36;
        case 119: return 35;
        case 116: return 33;
        case 121: return 34;
        default: break;
    }
    NSString *s = e.charactersIgnoringModifiers.uppercaseString;
    return s.length == 1 ? [s characterAtIndex:0] : 0;
}

@interface Surface : NSView <NSTextInputClient>
@property NSTask *child;
@property NSFileHandle *input;
@property NSFileHandle *output;
@property NSDictionary *frameData;
@property NSString *marked;
@property NSRange markSelection;
@property NSString *statePath;
@property NSArray *scheduled;
@property NSMutableDictionary *elements;
- (void)send:(NSInteger)kind a:(NSInteger)a b:(NSInteger)b c:(NSInteger)c d:(NSInteger)d text:(NSString *)text;
@end

@interface Action : NSAccessibilityElement
@property (weak) Surface *surface;
@property NSInteger identifierNumber;
@property NSInteger generation;
@property BOOL editable;
@property BOOL projecting;
@end
@implementation Action
- (void)setAccessibilityValue:(id)value {
    if (_projecting) { [super setAccessibilityValue:value]; return; }
    if (self.editable && self.isAccessibilityEnabled && [value isKindOfClass:NSString.class])
        [self.surface send:10 a:self.identifierNumber b:self.generation c:2 d:0 text:value];
}
- (BOOL)accessibilityPerformPress {
    if (!self.isAccessibilityEnabled || !self.surface) return NO;
    [self.surface send:10 a:self.identifierNumber b:self.generation c:0 d:0 text:nil];
    return YES;
}
- (void)setAccessibilityFocused:(BOOL)focused {
    if (focused && self.surface && [self.surface.frameData[@"focus"] integerValue] != self.identifierNumber)
        [self.surface send:10 a:self.identifierNumber b:self.generation c:1 d:0 text:nil];
}
- (BOOL)isAccessibilityFocused {
    return self.surface && [self.surface.frameData[@"focus"] integerValue] == self.identifierNumber;
}
@end

@implementation Surface
- (BOOL)isFlipped { return YES; }
- (BOOL)acceptsFirstResponder { return YES; }
- (BOOL)isAccessibilityElement { return YES; }
- (NSString *)accessibilityRole { return NSAccessibilityGroupRole; }
- (NSString *)accessibilityLabel { return @"Workspace"; }
- (NSRect)screenRect:(NSRect)r { return [self.window convertRectToScreen:[self convertRect:r toView:nil]]; }
- (NSArray *)accessibilityChildren {
    NSArray *roles = @[@"",NSAccessibilityButtonRole,NSAccessibilityTextAreaRole,NSAccessibilityRowRole,
                        NSAccessibilityStaticTextRole,NSAccessibilitySplitterRole,NSAccessibilityRadioButtonRole,NSAccessibilityStaticTextRole];
    NSMutableArray *children = [NSMutableArray array];
    NSMutableDictionary *current = [NSMutableDictionary dictionary];
    for (NSArray *n in _frameData[@"nodes"]) {
        Action *action = _elements[n[0]] ?: [Action new];
        action.surface = self;
        action.identifierNumber = [n[0] integerValue];
        action.generation = [_frameData[@"generation"] integerValue];
        action.accessibilityIdentifier = [n[0] stringValue];
        action.accessibilityParent = self;
        action.accessibilityRole = roles[[n[1] integerValue]];
        action.accessibilityLabel = n[7];
        action.editable = [n[1] intValue] == 2;
        action.projecting = YES;
        action.accessibilityValue = [n[8] length] ? n[8] : (([n[6] intValue] & 2) ? @YES : nil);
        action.projecting = NO;
        action.accessibilityEnabled = !([n[6] intValue] & 1);
        action.accessibilitySelected = !!([n[6] intValue] & 2);
        action.accessibilityFrame = [self screenRect:rect(n,2)];
        [children addObject:action];
        current[n[0]] = action;
    }
    _elements = current;
    return children;
}
- (id)accessibilityFocusedUIElement {
    [self accessibilityChildren];
    return _elements[_frameData[@"focus"]] ?: self;
}
- (id)accessibilityHitTest:(NSPoint)p {
    for (Action *a in self.accessibilityChildren.reverseObjectEnumerator)
        if (NSPointInRect(p, a.accessibilityFrame)) return a;
    return self;
}
- (void)start:(NSString *)path {
    _statePath = path;
    _child = [NSTask new];
    _child.executableURL = [[[NSBundle mainBundle].executableURL URLByDeletingLastPathComponent] URLByAppendingPathComponent:@"ShoalCore"];
    NSPipe *inPipe = [NSPipe pipe], *outPipe = [NSPipe pipe];
    _child.standardInput = inPipe;
    _child.standardOutput = outPipe;
    _input = inPipe.fileHandleForWriting;
    _output = outPipe.fileHandleForReading;
    NSError *err;
    if (![_child launchAndReturnError:&err]) { NSLog(@"%@",err); exit(2); }
    NSData *saved = [NSData dataWithContentsOfFile:path];
    id s = saved ? [NSJSONSerialization JSONObjectWithData:saved options:0 error:nil] : nil;
    if ([s isKindOfClass:NSArray.class] && [s count] == 6 && [s[5] isKindOfClass:NSString.class]) {
        BOOL valid = YES;
        for (int i=0; i<5; i++) valid &= [s[i] isKindOfClass:NSNumber.class];
        if (valid) {
            [self send:13 a:[s[0] intValue] b:[s[1] intValue] c:[s[2] intValue] d:[s[3] intValue] text:s[5]];
            [self send:14 a:[s[4] intValue] b:0 c:0 d:0 text:nil];
        }
    }
    [self resizeCore];
}
- (void)stop {
    if (!_child) return;
    NSData *data = [NSJSONSerialization dataWithJSONObject:_frameData[@"state"] options:0 error:nil];
    [data writeToFile:_statePath atomically:YES];
    [_input closeFile];
    [_child waitUntilExit];
    _child = nil;
}
- (void)send:(NSInteger)kind a:(NSInteger)a b:(NSInteger)b c:(NSInteger)c d:(NSInteger)d text:(NSString *)text {
    if (!_child) return;
    NSString *lf = [[text stringByReplacingOccurrencesOfString:@"\r\n" withString:@"\n"]
                    stringByReplacingOccurrencesOfString:@"\r" withString:@"\n"];
    NSData *body = [lf dataUsingEncoding:NSUTF8StringEncoding];
    if (body.length > 4096 || (body.length && memchr(body.bytes,0,body.length))) { NSBeep(); return; }
    NSString *s = [NSString stringWithFormat:@"%ld %ld %ld %ld %ld %lu\n",kind,MAX(a,0L),MAX(b,0L),MAX(c,0L),MAX(d,0L),body.length];
    NSMutableData *message = [[s dataUsingEncoding:NSUTF8StringEncoding] mutableCopy];
    if (body) [message appendData:body];
    [_input writeData:message];
    NSMutableData *reply = [NSMutableData data];
    do {
        NSData *chunk = [_output availableData];
        if (!chunk.length || reply.length + chunk.length > 750000) { NSLog(@"Invalid desktop response"); exit(2); }
        [reply appendData:chunk];
    } while (((const char *)reply.bytes)[reply.length-1] != '\n');
    NSNumber *previous = _frameData[@"focus"];
    NSDictionary *next = [NSJSONSerialization JSONObjectWithData:reply options:0 error:nil];
    if (kind == 17 && next[@"reuse"]) return;
    _frameData = next;
    if ([_frameData[@"version"] intValue] != 1) exit(2);
    if ([_frameData[@"copy"] length]) {
        NSPasteboard *board = NSPasteboard.generalPasteboard;
        [board clearContents]; [board setString:_frameData[@"copy"] forType:NSPasteboardTypeString];
    }
    if (previous && [previous isEqual:_frameData[@"focus"]]) {
        [self accessibilityChildren];
    } else {
        _marked = nil;
        NSAccessibilityPostNotification([self accessibilityFocusedUIElement],NSAccessibilityFocusedUIElementChangedNotification);
    }
    [self.inputContext invalidateCharacterCoordinates];
    self.needsDisplay = YES;
    NSArray *job = _frameData[@"service"];
    if (job.count && ![job isEqual:_scheduled]) {
        _scheduled = job;
        dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 100*NSEC_PER_MSEC),dispatch_get_main_queue(),^{
            if ([self.frameData[@"service"] isEqual:job])
                [self send:16 a:[job[2] intValue] b:[job[3] intValue] c:[job[0] integerValue] d:[job[5] integerValue] text:nil];
        });
    }
}
- (void)resizeCore { [self send:1 a:self.bounds.size.width b:self.bounds.size.height c:0 d:0 text:nil]; }
- (void)setFrameSize:(NSSize)newSize { [super setFrameSize:newSize]; [self resizeCore]; }
- (void)drawRect:(NSRect)dirty {
    for (NSArray *op in _frameData[@"ops"]) {
        int type = [op[0] intValue];
        if (type == 3) { [NSGraphicsContext restoreGraphicsState]; continue; }
        NSRect r = rect(op,1);
        if (type == 2) { [NSGraphicsContext saveGraphicsState]; NSRectClip(r); continue; }
        if (!NSIntersectsRect(dirty,r)) continue;
        if (type == 4) { paintPath(op,r); continue; }
        if (type == 0) {
            NSColor *fill = color(op[6]);
            if (op.count == 8) fill = [fill colorWithAlphaComponent:[op[7] doubleValue]/255];
            [fill setFill];
            CGFloat radius = [op[5] doubleValue];
            [[NSBezierPath bezierPathWithRoundedRect:r xRadius:radius yRadius:radius] fill];
        } else {
            NSInteger style = [op[6] intValue];
            CGFloat size = [op[5] doubleValue];
            CGFloat weight = style & 1 ? NSFontWeightSemibold : NSFontWeightRegular;
            NSFont *font = style & 2 ? [NSFont monospacedSystemFontOfSize:size weight:weight] :
                                          [NSFont systemFontOfSize:size weight:weight];
            NSDictionary *attrs = @{NSFontAttributeName:font,NSForegroundColorAttributeName:color(op[7])};
            [NSGraphicsContext saveGraphicsState];
            NSRectClip(r);
            NSAffineTransform *t = [NSAffineTransform transform];
            CGFloat width = [op[8] sizeWithAttributes:attrs].width;
            CGFloat dx = (style & 4) ? (r.size.width-width)/2 : (style & 8) ? r.size.width-width : 0;
            [t translateXBy:r.origin.x+MAX(dx,0) yBy:r.origin.y+2];
            if ((style & 16) && width > 0) [t scaleXBy:r.size.width/width yBy:1];
            else if (style & 2) [t scaleXBy:8.0/[@"M" sizeWithAttributes:attrs].width yBy:1];
            [t concat];
            [op[8] drawAtPoint:NSZeroPoint withAttributes:attrs];
            [NSGraphicsContext restoreGraphicsState];
        }
    }
}
- (void)point:(NSEvent *)e type:(NSInteger)kind {
    NSPoint p = [self convertPoint:e.locationInWindow fromView:nil];
    [self send:kind a:p.x b:p.y c:mods(e) d:0 text:nil];
}
- (void)mouseMoved:(NSEvent *)e {
    NSPoint p = [self convertPoint:e.locationInWindow fromView:nil];
    [self send:17 a:p.x b:p.y c:0 d:1 text:nil];
    NSInteger shape = [_frameData[@"cursor"] integerValue];
    NSCursor *cursor = @[NSCursor.arrowCursor,NSCursor.pointingHandCursor,NSCursor.IBeamCursor,
        NSCursor.resizeLeftRightCursor][shape];
    [cursor set];
}
- (void)mouseExited:(NSEvent *)e {
    [self send:17 a:0 b:0 c:1 d:1 text:nil];
    [NSCursor.arrowCursor set];
}
- (void)mouseDown:(NSEvent *)e { [self.window makeFirstResponder:self]; [self point:e type:2]; }
- (void)mouseDragged:(NSEvent *)e { [self point:e type:3]; }
- (void)mouseUp:(NSEvent *)e { [self point:e type:4]; }
- (void)rightMouseDown:(NSEvent *)e { [self point:e type:9]; }
- (void)scrollWheel:(NSEvent *)e {
    NSPoint p = [self convertPoint:e.locationInWindow fromView:nil];
    CGFloat dy = e.scrollingDeltaY * (e.hasPreciseScrollingDeltas ? 1 : 36);
    if (dy) [self send:5 a:p.x b:p.y c:dy<0 d:MAX(1,round(fabs(dy))) text:nil];
}
- (BOOL)performKeyEquivalent:(NSEvent *)e {
    if ((mods(e) & 2) && virtualKey(e) != 'Q' && virtualKey(e) != 'W' && virtualKey(e) != 'H') {
        [self keyDown:e]; return YES;
    }
    return [super performKeyEquivalent:e];
}
- (void)keyDown:(NSEvent *)e {
    NSInteger key = virtualKey(e), m = mods(e);
    if (self.hasMarkedText && [self.inputContext handleEvent:e]) return;
    if ((m & 2) && key == 'V') {
        NSString *s = [NSPasteboard.generalPasteboard stringForType:NSPasteboardTypeString];
        if (s) [self insertText:s replacementRange:NSMakeRange(NSNotFound,0)];
        return;
    }
    if ((m & 2) || (key < 32 && key != 0) || e.keyCode == 115 || e.keyCode == 116 || e.keyCode == 119 || e.keyCode == 121 || (key >= 33 && key <= 40 && e.keyCode >= 115) || e.keyCode == 117) {
        [self send:6 a:key b:m c:0 d:0 text:nil]; return;
    }
    if (key == 32) {
        Action *field = _elements[_frameData[@"focus"]];
        if (!field.editable) { [self send:6 a:32 b:m c:0 d:0 text:nil]; return; }
    }
    [self interpretKeyEvents:@[e]];
}
- (void)insertText:(id)s replacementRange:(NSRange)r {
    _marked = nil;
    [self send:7 a:0 b:0 c:0 d:0 text:[s isKindOfClass:NSString.class] ? s : [s string]];
}
- (void)setMarkedText:(id)s selectedRange:(NSRange)sel replacementRange:(NSRange)r {
    _marked = [s isKindOfClass:NSString.class] ? s : [s string];
    _markSelection = sel;
    [self send:8 a:0 b:0 c:0 d:0 text:_marked];
}
- (BOOL)hasMarkedText { return _marked.length > 0; }
- (void)unmarkText { _marked = nil; [self send:8 a:0 b:0 c:0 d:0 text:nil]; }
- (NSRange)markedRange { return self.hasMarkedText ? NSMakeRange(self.selectedRange.location,_marked.length) : NSMakeRange(NSNotFound,0); }
- (NSArray *)validAttributesForMarkedText { return @[]; }
- (NSRange)selectedRange {
    NSArray *sel = _frameData[@"selection"];
    NSData *utf = [_frameData[@"state"][5] dataUsingEncoding:NSUTF8StringEncoding];
    if (!utf || sel.count != 2) return NSMakeRange(0,0);
    NSInteger a = [[[NSString alloc] initWithBytes:utf.bytes length:[sel[0] integerValue] encoding:NSUTF8StringEncoding] length];
    NSInteger b = [[[NSString alloc] initWithBytes:utf.bytes length:[sel[1] integerValue] encoding:NSUTF8StringEncoding] length];
    return NSMakeRange(MIN(a,b),labs(a-b));
}
- (NSRect)firstRectForCharacterRange:(NSRange)range actualRange:(NSRangePointer)actual {
    if (actual) *actual = self.selectedRange;
    return [self screenRect:NSMakeRect([_frameData[@"caret"][0] intValue],[_frameData[@"caret"][1] intValue],2,20)];
}
- (NSUInteger)characterIndexForPoint:(NSPoint)p { return self.selectedRange.location; }
- (NSAttributedString *)attributedSubstringForProposedRange:(NSRange)r actualRange:(NSRangePointer)actual {
    NSString *s = _frameData[@"state"][5];
    if (r.location > s.length || r.length > s.length-r.location) return nil;
    if (actual) *actual = r;
    return [[NSAttributedString alloc] initWithString:[s substringWithRange:r]];
}
@end

#ifdef CRUDE_DESKTOP_TEST
#import "../../tests/workspace-mac.inc"
#endif
@interface Host : NSObject <NSWindowDelegate, NSApplicationDelegate>
@property NSWindow *window;
@property Surface *surface;
@end
@implementation Host
- (void)applicationDidFinishLaunching:(NSNotification *)note {
    NSMenu *bar = [NSMenu new], *app = [NSMenu new];
    NSMenuItem *menu = [NSMenuItem new];
    [bar addItem:menu]; menu.submenu = app;
    [app addItemWithTitle:@"Close" action:@selector(performClose:) keyEquivalent:@"w"];
    [app addItemWithTitle:@"Quit" action:@selector(terminate:) keyEquivalent:@"q"];
    NSApp.mainMenu = bar;
    self.window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,1240,800)
        styleMask:NSWindowStyleMaskTitled|NSWindowStyleMaskClosable|NSWindowStyleMaskMiniaturizable|NSWindowStyleMaskResizable
        backing:NSBackingStoreBuffered defer:NO];
    _window.delegate = self; _window.contentMinSize = NSMakeSize(420,440);
    _window.title = @"Shoal"; _window.releasedWhenClosed = NO;
    self.surface = [[Surface alloc] initWithFrame:_window.contentView.bounds];
    _window.contentView = _surface;
    NSString *dir = [NSSearchPathForDirectoriesInDomains(NSApplicationSupportDirectory,NSUserDomainMask,YES).firstObject
        stringByAppendingPathComponent:@"Crude/Shoal"];
#ifdef CRUDE_DESKTOP_TEST
    dir = NSProcessInfo.processInfo.environment[@"CRUDE_TEST_DIR"];
    if (!dir.length) exit(2);
#endif
    [[NSFileManager defaultManager] createDirectoryAtPath:dir withIntermediateDirectories:YES attributes:nil error:nil];
    [_surface start:[dir stringByAppendingPathComponent:@"workspace.json"]];
    [_surface addTrackingArea:[[NSTrackingArea alloc] initWithRect:NSZeroRect
        options:NSTrackingInVisibleRect|NSTrackingMouseMoved|NSTrackingMouseEnteredAndExited|NSTrackingActiveInKeyWindow
        owner:_surface userInfo:nil]];
    [_window center]; [_window makeKeyAndOrderFront:nil]; [_window makeFirstResponder:_surface];
    [NSApp activateIgnoringOtherApps:YES];
#ifdef CRUDE_DESKTOP_TEST
    dispatch_async(dispatch_get_main_queue(),^{ validate(self.window,self.surface,dir); });
#endif
}
- (void)windowDidResignKey:(NSNotification *)n { [_surface send:15 a:0 b:0 c:0 d:0 text:nil]; }
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)app { return YES; }
- (void)applicationWillTerminate:(NSNotification *)n { [_surface stop]; }
@end
int main(void) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        Host *host = [Host new];
        NSApp.delegate = host;
        [NSApp setActivationPolicy:NSApplicationActivationPolicyRegular];
        [NSApp run];
        (void)host.window;
    }
    return 0;
}
