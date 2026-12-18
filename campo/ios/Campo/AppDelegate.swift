import UIKit

/// The app, with one scene (UIApplicationSceneManifest of Info.plist), whose window shows the page (SceneDelegate). Apps
/// built with the iOS 27 SDK launch only with the UIScene life cycle: without it, UIKit stops them at once.
@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]? = nil) -> Bool {
        true
    }
}

/// The window of the app in its scene, with the page (WebViewController).
final class SceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(_ scene: UIScene, willConnectTo session: UISceneSession,
               options connectionOptions: UIScene.ConnectionOptions) {
        guard let scene = scene as? UIWindowScene else { return }
        let w = UIWindow(windowScene: scene)
        w.rootViewController = WebViewController()
        w.makeKeyAndVisible()
        window = w
    }
}
