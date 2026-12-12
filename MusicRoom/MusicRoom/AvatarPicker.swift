//
//  AvatarPicker.swift
//  MusicRoom
//
//  Created by Mess on 12/12/26.
//

import Foundation
import SwiftUI

/// The Male/Female switch and the grid of preset avatars.
/// Used by ProfileSetupView and EditProfileView.
struct AvatarPicker: View {
    @Binding var avatar: PresetAvatar?
    @State private var gender: AvatarGender = .female

    private let columns = Array(repeating: GridItem(.flexible(), spacing: 12), count: 4)

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Choose an avatar")
                .font(.footnote)
                .foregroundStyle(CustomColors.textSecondary)

            Picker("Avatar style", selection: $gender) {
                ForEach(AvatarGender.allCases) { gender in
                    Text(gender.title).tag(gender)
                }
            }
            .pickerStyle(.segmented)

            LazyVGrid(columns: columns, spacing: 12) {
                ForEach(PresetAvatar.all(for: gender)) { preset in
                    Button {
                        withAnimation(.spring(duration: 0.25)) {
                            avatar = preset
                        }
                    } label: {
                        AvatarView(avatar: preset, size: 64)
                            .overlay {
                                Circle().stroke(CustomColors.accentPrimary,
                                                lineWidth: avatar == preset ? 3 : 0)
                            }
                    }
                    .buttonStyle(.plain)
                }
            }
        }
        .onAppear {
            if let avatar, avatar.id.hasPrefix("male") {
                gender = .male
            }
        }
    }
}
