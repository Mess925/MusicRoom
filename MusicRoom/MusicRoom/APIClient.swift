//
//  APIClient.swift
//  MusicRoom
//
//  Created by Mess on 10/12/26.
//

import Foundation

struct Credentials: Encodable {
    let email: String
    let password: String
}

struct TokenPair: Decodable {
    let accessToken: String
    let refreshToken: String
    let tokenType: String
    let expiresIn: Int
}

enum APIError: Error {
    case server(status: Int)   // the server said "no" (e.g. 401, 409)
}

struct APIClient {
    // Where the server lives. Local server for now; the live one later.
    static let baseURL = URL(string: "http://localhost:8000")!

    // Send `body` as JSON to `path` with POST, and read the reply as `Reply`.
    static func post<Reply: Decodable>(_ path: String, body: some Encodable) async throws -> Reply {
        // 1. Build the request
        let url = baseURL.appending(path: path)
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(body)

        // 2. Send it and wait for the reply
        let (data, response) = try await URLSession.shared.data(for: request)

        // 3. Did the server say OK?
        let status = (response as? HTTPURLResponse)?.statusCode ?? 0
        guard (200..<300).contains(status) else {
            throw APIError.server(status: status)
        }

        // 4. Turn the reply JSON into a Swift struct
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try decoder.decode(Reply.self, from: data)
    }
}
