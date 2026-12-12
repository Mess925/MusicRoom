//
//  UserProfile.swift
//  MusicRoom
//

import Foundation
import SwiftUI

enum AvatarGender: String, CaseIterable, Identifiable {
    case male, female

    var id: Self { self }

    var title: String {
        switch self {
        case .male: "Male"
        case .female: "Female"
        }
    }
}

/// A built-in avatar. Users pick one of these; there are no photo uploads.
/// `id` is what the backend stores (e.g. "female-3").
struct PresetAvatar: Identifiable, Hashable {
    let id: String
    let emoji: String
    let background: Color

    static func all(for gender: AvatarGender) -> [PresetAvatar] {
        let emojis: [String] = switch gender {
        case .male: ["🐦", "👨🏻", "👨🏽", "👨🏿", "🧔🏻", "👱🏼‍♂️", "👨🏾‍🦱", "👨🏻‍🦰"]
        case .female: ["👩‍🎤", "👩🏻", "👩🏽", "👩🏿", "👱🏼‍♀️", "👩🏾‍🦱", "👩🏻‍🦰", "👩🏽‍🦳"]
        }
        return emojis.enumerated().map { index, emoji in
            PresetAvatar(id: "\(gender.rawValue)-\(index + 1)",
                         emoji: emoji,
                         background: backgrounds[index % backgrounds.count])
        }
    }

    private static let backgrounds: [Color] = [
        Color(hex: "F6C9B4"), Color(hex: "C9DDF6"), Color(hex: "D8F0C9"), Color(hex: "F3E2A9"),
        Color(hex: "E2CCF3"), Color(hex: "F6C9DD"), Color(hex: "C9F0EA"), Color(hex: "E8D9C9"),
    ]
}

struct UserProfile {
    var displayName: String
    var avatar: PresetAvatar
}

/// Who is signed in. Lives in RootView and is shared through the environment.
/// Later this is where the login token and the server calls will go.
@Observable
final class Session {
    var email: String?
    var profile: UserProfile?
    var tokens: TokenPair?          // the server's "logged in" passes
    
    init() {
        if let data = Keychain.load("tokens") {
            tokens = try? JSONDecoder().decode(TokenPair.self, from: data)
        }
    }
    // Create a new account. On success, we're signed in.
    func signUp(email: String, password: String) async throws {
        let credentials = Credentials(email: email, password: password)
        tokens = try await APIClient.post("auth/signup", body: credentials)
        self.email = email
        saveTokens()
    }
    
    // Sign in to an existing account.
    func signIn(email: String, password: String) async throws {
        let credentials = Credentials(email: email, password: password)
        tokens = try await APIClient.post("auth/signin", body: credentials)
        self.email = email
        
        saveTokens()
    }
    
    func signOut() async {
        if let tokens {
            let body = RefreshRequest(refreshToken: tokens.refreshToken)
            _ = try? await APIClient.send("auth/signout", body: body)
        }
        forget()
    }
    
    func loadMe() async {
        guard let me: UserDetails = try? await withToken({ token in
            try await APIClient.get("users/me", token: token)
        }) else { return }
        email = me.email
        
        let presets = PresetAvatar.all(for: .male) + PresetAvatar.all(for: .female)
        if let name = me.displayName{
           let preset = presets.first(where: {$0.id == me.avatar}) ?? presets[0]
            profile = UserProfile(displayName: name, avatar: preset)
        }
    }
    
    func updateProfile(_ newprofile: UserProfile) async throws {
        guard tokens != nil else { return }

        let body = ProfileUpdate(displayName: newprofile.displayName, avatar: newprofile.avatar.id)
        _ = try await withToken { @MainActor token in
            try await APIClient.send("users/me", method: "PATCH", token: token, body: body)
        }
        profile = newprofile
    }
    
    private func withToken<T>(_ call: (String) async throws -> T) async throws -> T {
        guard let tokens else { throw APIError.server(status: 401)}
        do {
            return try await call(tokens.accessToken)
        }
        catch APIError.server(status: 401) {
            try await refresh()
            guard let refersh = self.tokens else {
                throw APIError.server(status: 401)
            }
            return try await call(refersh.accessToken)
        }
    }
    
    private func refresh() async throws {
        guard let tokens else { throw APIError.server(status: 401) }
        let body = RefreshRequest(refreshToken: tokens.refreshToken)
        do {
            self.tokens = try await APIClient.post("auth/refresh", body: body)
        } catch APIError.server(status: 401) {
            forget()
            throw APIError.server(status: 401)
        }
        saveTokens()
    }
    
    private func forget() {
        tokens = nil
        email = nil
        profile = nil
        Keychain.delete("tokens")
    }
    
    private func saveTokens() {
        guard let tokens else { return }
        if let data = try? JSONEncoder().encode(tokens) {
            Keychain.save(data, for: "tokens")
        }
    }
    
}

struct AvatarView: View {
    let avatar: PresetAvatar?
    var size: CGFloat = 96
    
    var body: some View {
        ZStack {
            if let avatar {
                avatar.background
                Text(avatar.emoji)
                    .font(.system(size: size * 0.55))
            } else {
                CustomColors.backgroundSecondary
                Image(systemName: "person.fill")
                    .font(.system(size: size * 0.4))
                    .foregroundStyle(CustomColors.textSecondary)
            }
        }
        .frame(width: size, height: size)
        .clipShape(Circle())
    }
}
