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

struct TokenPair: Codable {
    let accessToken: String
    let refreshToken: String
    let tokenType: String
    let expiresIn: Int
}

struct RefreshRequest: Encodable {
    let refreshToken: String
}

struct UserDetails: Decodable {
    let email: String
    let displayName: String?
    let avatar: String?
}

struct ProfileUpdate: Encodable {
    let displayName: String
    let avatar: String
}

enum APIError: Error {
    case server(status: Int)   // the server said "no" (e.g. 401, 409)
}

struct APIClient {
    #if DEBUG
    static let baseURL = URL(string: "http://localhost:8000")!
    #else
    static let baseURL = URL(string: "https://musicroom-api-660912391185.asia-southeast1.run.app")!
    #endif
    
    @discardableResult
    static func send(_ path: String, method: String = "POST", token: String? = nil ,body: some Encodable) async throws -> Data {
        
        let url = baseURL.appending(path: path)
        var request = URLRequest(url: url)
        request.httpMethod = method
        if let token {
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        let encoder = JSONEncoder()
        encoder.keyEncodingStrategy = .convertToSnakeCase
        request.httpBody = try encoder.encode(body)
        
        let (data, response) = try await URLSession.shared.data(for: request)
        let status = (response as? HTTPURLResponse)? .statusCode ?? 0
        guard (200..<300).contains(status) else {
            throw APIError.server(status: status)
        }
        return data
    }
    
    static func post<Reply: Decodable>(_ path: String, body: some Encodable) async throws -> Reply {
        let data = try await send(path,body: body)
        
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try decoder.decode(Reply.self, from: data)
    }

    static func get<Reply: Decodable>(_ path: String, token: String) async throws -> Reply {
        let url = baseURL.appending(path: path)
        var request = URLRequest(url: url)
        request.httpMethod = "GET"
        request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        
        let (data, response) = try await URLSession.shared.data(for: request)
        let status = (response as? HTTPURLResponse)? .statusCode ?? 0
        guard(200..<300).contains(status) else {
            throw APIError.server(status: status)
        }
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        return try decoder.decode(Reply.self, from: data)
    }
}
